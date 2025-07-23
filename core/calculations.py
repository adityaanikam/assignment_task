def calculate_monthly_emi(principal, annual_rate, tenure_months):
    """
    Calculate EMI using compound interest formula:
    EMI = P * r * (1+r)^n / ((1+r)^n - 1)
    Where:
        P = Principal loan amount
        r = Monthly interest rate (annual_rate/12/100)
        n = Number of months
    Handles zero interest and zero tenure edge cases.
    Returns EMI as float rounded to 2 decimals.
    """
    if tenure_months <= 0:
        return 0.0
    r = annual_rate / (12 * 100)
    P = float(principal)
    n = int(tenure_months)
    if r == 0:
        return round(P / n, 2)
    emi = P * r * (1 + r) ** n / ((1 + r) ** n - 1)
    return round(emi, 2)

def calculate_total_interest(principal, emi, tenure):
    """
    Calculate total interest paid over the loan tenure.
    principal: original loan amount
    emi: monthly EMI
    tenure: number of months
    Returns total interest as float rounded to 2 decimals.
    """
    total_payment = emi * tenure
    total_interest = total_payment - principal
    return round(total_interest, 2)

def calculate_remaining_amount(original_amount, emis_paid, monthly_emi):
    """
    Calculate remaining amount to be paid on a loan.
    original_amount: total loan amount
    emis_paid: number of EMIs already paid
    monthly_emi: EMI amount
    Returns remaining amount as float rounded to 2 decimals.
    """
    paid = emis_paid * monthly_emi
    remaining = original_amount - paid
    return round(max(remaining, 0), 2) 