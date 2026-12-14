"""Small typed client for the email calls used by the property workflow."""

from __future__ import annotations

import json
import os
import time
import uuid
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any, Callable, Mapping


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Mapping[str, Any], status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class EmailRequest:
    to: str
    subject: str
    html: str


@dataclass(frozen=True)
class TemplateRequest:
    name: str
    subject: str
    html: str


Transport = Callable[[str, str, Mapping[str, str], bytes], tuple[int, Mapping[str, str], bytes]]


class EmailApi:
    def __init__(self, api_key: str | None = None, transport: Transport | None = None) -> None:
        self.api_key = api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")
        self.transport = transport or self._request

    @staticmethod
    def _request(method: str, path: str, headers: Mapping[str, str], body: bytes) -> tuple[int, Mapping[str, str], bytes]:
        request = urllib.request.Request(
            f"https://api.infrai.cc{path}", data=body, headers=dict(headers), method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.status, dict(response.headers), response.read()
        except urllib.error.HTTPError as error:
            return error.code, dict(error.headers), error.read()

    def _call(self, method: str, path: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Idempotency-Key": f"property-mail-{payload.get('name', payload.get('template_id', payload.get('to', 'request')))}",
        }
        delay = 1.0
        for attempt in range(4):
            status, response_headers, raw = self.transport(method, path, headers, body)
            envelope = json.loads(raw.decode("utf-8"))
            if status == 429 and attempt < 3:
                retry_after = response_headers.get("Retry-After")
                time.sleep(float(retry_after) if retry_after else delay)
                delay *= 2
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500:
                raise InfraiError("UPSTREAM_ERROR", envelope.get("error") or {}, status)
            return envelope.get("data") or {}
        raise InfraiError("RATE_LIMITED", {}, 429)

    def create_template(self, template: TemplateRequest) -> Mapping[str, Any]:
        # The namespaced call is the application idiom: infrai.email.template.create
        return self._call("POST", "/v1/email/template/create", asdict(template))

    def preview_template(self, template_id: str, template_vars: Mapping[str, str]) -> Mapping[str, Any]:
        return self._call("POST", f"/v1/email/template/preview/{template_id}", {"vars": template_vars})

    def delete_template(self, template_id: str) -> Mapping[str, Any]:
        return self._call("DELETE", f"/v1/email/template/delete/{template_id}", {"template_id": template_id})

    def send(self, email: EmailRequest) -> Mapping[str, Any]:
        return self._call("POST", "/v1/email/send", asdict(email))
