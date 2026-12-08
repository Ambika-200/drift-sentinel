
EVALUATION_DATASET = [

    # ==========================================
    # POSITIVE QUERIES — RELEVANT CODE EXISTS
    # ==========================================

    {
        "requirement_id": "REQ-LOGIN",
        "query": "Users must be able to log in securely.",
        "relevant_evidence_ids": {
            "auth\\login.py-chunk-1",
            "app.java-chunk-1"
        }
    },
    {
        "requirement_id": "REQ-LOGIN-ALT",
        "query": "The application should provide a user login function.",
        "relevant_evidence_ids": {
            "auth\\login.py-chunk-1",
            "app.java-chunk-1"
        }
    },

    {
        "requirement_id": "REQ-REGISTER",
        "query": "Users must be able to register a new account.",
        "relevant_evidence_ids": {
            "script.js-chunk-1"
        }
    },
    {
        "requirement_id": "REQ-REGISTER-ALT",
        "query": "The system should support creating new user accounts.",
        "relevant_evidence_ids": {
            "script.js-chunk-1"
        }
    },

    {
        "requirement_id": "REQ-DELETE",
        "query": "The system must allow users to delete their accounts.",
        "relevant_evidence_ids": {
            "service.py-chunk-1"
        }
    },
    {
        "requirement_id": "REQ-DELETE-ALT",
        "query": "Users should be able to remove their accounts from the system.",
        "relevant_evidence_ids": {
            "service.py-chunk-1"
        }
    },


    # ==========================================
    # NEGATIVE QUERIES — NO RELEVANT CODE EXISTS
    # ==========================================

    {
        "requirement_id": "REQ-PASSWORD",
        "query": "Users must be able to reset forgotten passwords.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-PAYMENT",
        "query": "Users must be able to make online payments using credit cards.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-CHANGE-PASSWORD",
        "query": "Users must be able to change their account password.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-DEACTIVATE",
        "query": "Administrators must be able to deactivate user accounts.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-NOTIFICATION",
        "query": "The system must send email notifications to users.",
        "relevant_evidence_ids": set()
    },

    # Hard negatives: similar concepts, different functionality

    {
        "requirement_id": "REQ-OTP",
        "query": "Users must receive a one-time password during login.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-LOGIN-RESET",
        "query": "Users must be able to recover their login credentials.",
        "relevant_evidence_ids": set()
    },
    {
        "requirement_id": "REQ-ACCOUNT-SUSPEND",
        "query": "Administrators must be able to suspend user accounts temporarily.",
        "relevant_evidence_ids": set()
    }
]
