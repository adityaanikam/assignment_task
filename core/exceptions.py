class CreditScoreCalculationError(Exception):
    """Raised when credit score calculation fails."""

class LoanEligibilityError(Exception):
    """Raised when loan eligibility check fails."""

class InsufficientCreditError(Exception):
    """Raised when customer has insufficient credit."""

class InvalidLoanParametersError(Exception):
    """Raised when loan parameters are invalid.""" 