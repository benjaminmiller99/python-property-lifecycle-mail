from property_mail import MaintenanceRequest, choose_lifecycle_message


def test_due_inspection_selects_reminder_template() -> None:
    request = MaintenanceRequest("tenant@example.com", "Maple House", "Annual check", True)
    assert choose_lifecycle_message(request) == (
        "inspection-reminder",
        "Inspection reminder for Maple House",
    )
