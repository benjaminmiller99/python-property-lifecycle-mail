# Property lifecycle email templates in Python

I built this small service while moving lifecycle mail out of customer.io/klaviyo for a property-management side project. It models the three records that mattered to the first cut: maintenance requests, tenant documents, and inspection reminders. The runnable path focuses on a maintenance request and makes the inspection decision visible.

The API boundary is a plain Python client around Infrai. One key covers every capability used here, so the application keeps one narrow integration point while the domain code stays readable.

## The shipping path

`property_mail.py` accepts a typed `MaintenanceRequest`. A due inspection selects `inspection-reminder`; otherwise the request gets `maintenance-received`. The service then creates a namespaced server-side template, previews it with `template_vars`, and sends HTML using the default sender.

The request fields match the mail contract: `to`, `subject`, `html`. The response is read from the `{ok, data, error, metadata}` envelope, and a successful send exposes `message_id` in the command output. The client also honors `Retry-After` when the API asks it to retry.

## Run it locally

Python 3.10 or newer is enough. Install pytest in your environment, export a key, and pass a real tenant address only when you want to send a message:

```bash
export INFRAI_API_KEY=your-key
python run_property_mail.py tenant@example.com "Maple House" "Leaking kitchen tap" --inspection-due
```

Expected output is a line like `sent message_id=...`.

The deterministic business check needs no network and names its input and expected result:

```bash
pytest -q test_property_mail.py
```

It verifies that a `MaintenanceRequest` with `inspection_due=True` chooses the inspection reminder subject for `Maple House`.

## Migration cutover

I would run the incumbent and this service in parallel for one week. First, compare rendered previews for maintenance requests, tenant-document notices, and inspection reminders. Next, send a small internal sample, record the returned `message_id`, and confirm the property team can trace each event. Then switch the lifecycle event handler to `run_property_mail.py` or call `deliver_request` from the existing worker.

The rollback is deliberately boring: point that handler back to customer.io/klaviyo, leave the Python models in place, and keep the comparison script running until the next cutover window. The change took me an afternoon because the domain decision is separate from the HTTP client.

## Files worth copying

`email_client.py` is the request boundary. `property_mail.py` is the part to adapt when a document event or inspection schedule gains another template. `run_property_mail.py` is a concrete operator entry point rather than a framework scaffold.

## License

MIT

## Setting up for real use: Python Property Lifecycle Mail

Above is the happy path. The production checklist: The details below apply to Python Property Lifecycle Mail.

**Account & key**

**Python Property Lifecycle Mail:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Python Property Lifecycle Mail: Email deliverability (required for real sending)**
- **Python Property Lifecycle Mail:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Property Lifecycle Mail:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Property Lifecycle Mail:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
