
from rag_engine import retrieve_evidence, verify_evidence


def get_retrieved_files(requirement):
    evidence = retrieve_evidence(requirement)

    return [
        item["file"].replace("\\", "/")
        for item in evidence
    ]


def test_login_requirement_retrieves_login_code():
    files = get_retrieved_files(
        "Users must be able to log in securely."
    )

    assert any("login.py" in file for file in files)


def test_registration_requirement_retrieves_registration_code():
    files = get_retrieved_files(
        "Users must be able to register a new account."
    )

    assert any("script.js" in file for file in files)


def test_deletion_requirement_retrieves_deletion_code():
    files = get_retrieved_files(
        "The system must allow users to delete their accounts."
    )

    assert any("service.py" in file for file in files)


def test_password_reset_requirement_returns_no_evidence():
    files = get_retrieved_files(
        "Users must be able to reset forgotten passwords."
    )

    assert files == []


def test_payment_requirement_returns_no_evidence():
    files = get_retrieved_files(
        "Users must be able to make online payments using credit cards."
    )

    assert files == []
def test_verification_allows_meaningful_logic_with_print():

    evidence = {
        "code": '''
def calculate_total(price, quantity):
    print("Calculating total")
    total = price * quantity
    return total
'''
    }

    result = verify_evidence(evidence)

    assert result["classification"] == "Potential Evidence"

def test_login_verification_rejects_return_true():

    evidence = {
        "code": """
def authenticate_user(username, password):
    return True
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to log in securely."
    )

    assert result["classification"] == "Insufficient Evidence"


def test_login_verification_accepts_credential_check():

    evidence = {
        "code": """
def authenticate_user(username, password):
    verify_credentials(username, password)
    create_session(username)
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to log in securely."
    )

    assert result["classification"] == "Potential Evidence"


def test_non_login_requirement_allows_meaningful_logic():

    evidence = {
        "code": """
def calculate_total(price, quantity):
    total = price * quantity
    return total
"""
    }

    result = verify_evidence(
        evidence,
        requirement="The system must calculate the total price."
    )

    assert result["classification"] == "Potential Evidence"

def test_registration_rejects_console_log_only():

    evidence = {
        "code": """
function registerUser() {
    console.log("User registered");
}
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to register a new account."
    )

    assert result["classification"] == "Insufficient Evidence"


def test_registration_accepts_validation_and_storage():

    evidence = {
        "code": """
def register_user(user):
    validate_user(user)
    database.save(user)
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to register a new account."
    )

    assert result["classification"] == "Potential Evidence"


def test_deletion_rejects_print_only():

    evidence = {
        "code": """
def delete_user():
    print("User deleted")
"""
    }

    result = verify_evidence(
        evidence,
        requirement="The system must allow users to delete their accounts."
    )

    assert result["classification"] == "Insufficient Evidence"


def test_deletion_accepts_actual_delete_operation():

    evidence = {
        "code": """
def delete_user(user_id):
    database.delete(user_id)
"""
    }

    result = verify_evidence(
        evidence,
        requirement="The system must allow users to delete their accounts."
    )

    assert result["classification"] == "Potential Evidence"


def test_payment_rejects_success_message_only():

    evidence = {
        "code": """
def process_payment():
    print("Payment successful")
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to make online payments."
    )

    assert result["classification"] == "Insufficient Evidence"



def test_payment_accepts_gateway_operation():

    evidence = {
        "code": """
def process_payment(amount):
    payment_result = stripe.createPaymentIntent(amount)
    return payment_result
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to make online payments."
    )

    assert result["classification"] == "Potential Evidence"


def test_java_login_rejects_print_only():

    evidence = {
        "code": """
public class Auth {
    public void loginUser() {
        System.out.println("Login successful");
    }
}
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to log in securely."
    )

    assert result["classification"] == "Insufficient Evidence"


def test_java_login_accepts_credential_check():

    evidence = {
        "code": """
public class Auth {
    public boolean loginUser(String password) {
        return checkPassword(password);
    }
}
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to log in securely."
    )

    assert result["classification"] == "Potential Evidence"


def test_javascript_registration_rejects_console_log():

    evidence = {
        "code": """
function registerUser() {
    console.log("User registered");
}
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to register an account."
    )

    assert result["classification"] == "Insufficient Evidence"


def test_javascript_registration_accepts_validation_and_storage():

    evidence = {
        "code": """
function registerUser(user) {
    validateUser(user);
    database.save(user);
}
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to register an account."
    )

    assert result["classification"] == "Potential Evidence"


def test_javascript_deletion_accepts_delete_operation():

    evidence = {
        "code": """
function deleteUser(userId) {
    database.delete(userId);
}
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to delete their accounts."
    )

    assert result["classification"] == "Potential Evidence"


def test_python_payment_rejects_success_message():

    evidence = {
        "code": """
def process_payment():
    print("Payment successful")
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to make online payments."
    )

    assert result["classification"] == "Insufficient Evidence"

def test_payment_rejects_ignored_gateway_result():

    evidence = {
        "code": """
def process_payment(amount):
    stripe.createPaymentIntent(amount)
    print("Payment successful")
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to make online payments."
    )

    assert result["classification"] == "Insufficient Evidence"


def test_registration_rejects_fake_validation():

    evidence = {
        "code": """
def validate_user(user):
    return True

def register_user(user):
    validate_user(user)
    database.save(user)
"""
    }

    result = verify_evidence(
        evidence,
        requirement="Users must be able to register an account."
    )

    assert result["classification"] == "Insufficient Evidence"
