PROJECT_ID = "b1ee933047e8de78"

def evidence(file, chunk):
    return f"{PROJECT_ID}:{file}-chunk-{chunk}"


EVALUATION_DATASET = [
    {
        "requirement_id": "REQ-LOGIN",
        "query": "Users must be able to log in using their email and password.",
        "relevant_evidence_ids": {
            evidence("auth/login.py", 1)
        }
    },
    {
        "requirement_id": "REQ-REGISTER",
        "query": "New users must be able to create accounts with validated details and hashed passwords.",
        "relevant_evidence_ids": {
            evidence("auth/registration.py", 1),
            evidence("auth/registration.py", 2)
        }
    },
    {
        "requirement_id": "REQ-RESET-TOKEN",
        "query": "Users must be able to generate a secure password reset token with an expiry time.",
        "relevant_evidence_ids": {
            evidence("auth/password_reset.py", 1),
            evidence("auth/password_reset.py", 2)
        }
    },
    {
        "requirement_id": "REQ-RESET-PASSWORD",
        "query": "Users must be able to reset forgotten passwords using a valid unused token.",
        "relevant_evidence_ids": {
            evidence("auth/password_reset.py", 3),
            evidence("auth/password_reset.py", 4)
        }
    },
    {
        "requirement_id": "REQ-CREATE-EVENT",
        "query": "Administrators must be able to create events with a title description and date.",
        "relevant_evidence_ids": {
            evidence("events/event_management.py", 1)
        }
    },
    {
        "requirement_id": "REQ-VIEW-EVENTS",
        "query": "Users must be able to view the list of available events.",
        "relevant_evidence_ids": {
            evidence("events/event_management.py", 2)
        }
    },
    {
        "requirement_id": "REQ-UPDATE-EVENT",
        "query": "Administrators must be able to update existing event details.",
        "relevant_evidence_ids": {
            evidence("events/event_management.py", 3)
        }
    },
    {
        "requirement_id": "REQ-DELETE-EVENT",
        "query": "Administrators must be able to delete existing events.",
        "relevant_evidence_ids": {
            evidence("events/event_management.py", 4)
        }
    },
    {
        "requirement_id": "REQ-REGISTER-EVENT",
        "query": "Students must be able to register for events after checking their role and event existence.",
        "relevant_evidence_ids": {
            evidence("events/event_registration.py", 1),
            evidence("events/event_registration.py", 2)
        }
    },
    {
        "requirement_id": "REQ-VIEW-REGISTRATIONS",
        "query": "Students must be able to view events they have registered for.",
        "relevant_evidence_ids": {
            evidence("events/event_registration.py", 3)
        }
    },
    {
        "requirement_id": "REQ-EMAIL-CONFIRMATION",
        "query": "The system must generate and record email confirmations after event registration.",
        "relevant_evidence_ids": {
            evidence("notifications/email_service.py", 1),
            evidence("notifications/email_service.py", 2)
        }
    },
    {
        "requirement_id": "REQ-ADMIN-PARTICIPANTS",
        "query": "Administrators must be able to view registered participants for an event.",
        "relevant_evidence_ids": {
            evidence("admin.py", 1),
            evidence("admin.py", 2)
        }
    },

    # Negative queries: functionality not present in the indexed source
    {
        "requirement_id": "REQ-PAYMENT",
        "query": "Users must be able to pay event registration fees using credit cards.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-OTP",
        "query": "Users must receive a one-time password during login.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-ACCOUNT-DELETE",
        "query": "Users must be able to permanently delete their own accounts.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-PROFILE-PICTURE",
        "query": "Users must be able to upload and change their profile pictures.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-CHANGE-PASSWORD",
        "query": "Authenticated users must be able to change their current password without a reset token.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-EVENT-WAITLIST",
        "query": "Students must be able to join a waiting list when an event is full.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-ATTENDANCE",
        "query": "Administrators must be able to record student attendance at events.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-SMS",
        "query": "The system must send SMS notifications for event registrations.",
        "relevant_evidence_ids": set()
    }
]
