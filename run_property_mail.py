from __future__ import annotations

import argparse

from email_client import EmailApi
from property_mail import MaintenanceRequest, deliver_request


def main() -> None:
    parser = argparse.ArgumentParser(description="Send one property lifecycle email")
    parser.add_argument("to")
    parser.add_argument("property_name")
    parser.add_argument("issue")
    parser.add_argument("--inspection-due", action="store_true")
    args = parser.parse_args()
    result = deliver_request(
        EmailApi(),
        MaintenanceRequest(args.to, args.property_name, args.issue, args.inspection_due),
    )
    print(f"sent message_id={result.get('message_id')}")


if __name__ == "__main__":
    main()
