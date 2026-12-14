"""Business decision and lifecycle mail workflow for a rental team."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping
from uuid import uuid4

from email_client import EmailApi, EmailRequest, TemplateRequest


@dataclass(frozen=True)
class MaintenanceRequest:
    tenant_email: str
    property_name: str
    issue: str
    inspection_due: bool = False


def choose_lifecycle_message(request: MaintenanceRequest) -> tuple[str, str]:
    if request.inspection_due:
        return "inspection-reminder", f"Inspection reminder for {request.property_name}"
    return "maintenance-received", f"Maintenance request received for {request.property_name}"


def deliver_request(api: EmailApi, request: MaintenanceRequest) -> Mapping[str, object]:
    template_name, subject = choose_lifecycle_message(request)
    template = TemplateRequest(
        name=f"property-lifecycle-{template_name}-{uuid4().hex[:10]}",
        subject=subject,
        html=f"<p>{subject}</p><p>{request.issue}</p>",
    )
    created = api.create_template(template)
    template_id = str(created.get("template_id", template.name))
    try:
        api.preview_template(template_id, {"property_name": request.property_name, "issue": request.issue})
        return api.send(EmailRequest(to=request.tenant_email, subject=subject, html=template.html))
    finally:
        api.delete_template(template_id)
