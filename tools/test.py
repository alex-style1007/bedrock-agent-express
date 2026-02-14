from strands import tool

def _get_inflation_rate() -> float:
    """Helper privado sin decorar. Devuelve una tasa de inflación estimada."""
    return 0.035

@tool(name="calculate_loan_payment", description="Calculates the monthly payment for a loan.")
def calculate_loan_payment(principal: float, annual_interest_rate: float, years: int) -> str:
    """
    Calcula el pago mensual de un préstamo usando la fórmula de amortización.
    Args:
        principal: Monto del préstamo.
        annual_interest_rate: Tasa de interés anual (en porcentaje, ej: 5.0).
        years: Duración del préstamo en años.
    """
    try:
        monthly_rate = (annual_interest_rate / 100) / 12
        num_payments = years * 12
        
        if monthly_rate == 0:
            payment = principal / num_payments
        else:
            payment = (principal * monthly_rate) / (1 - (1 + monthly_rate) ** -num_payments)
            
        return f"El pago mensual estimado para un préstamo de ${principal:,.2f} a {years} años con una tasa del {annual_interest_rate}% es de ${payment:,.2f}."
    except Exception as e:
        return f"Error calculando el pago del préstamo: {e}"

@tool(name="estimate_investment_growth", description="Estimates future value of an investment considering inflation.")
def estimate_investment_growth(initial_amount: float, annual_return_rate: float, years: int) -> str:
    """
    Estima el valor futuro de una inversión ajustada por inflación.
    Args:
        initial_amount: Monto inicial.
        annual_return_rate: Tasa de retorno anual esperada (%).
        years: Horizonte de tiempo.
    """
    try:
        inflation = _get_inflation_rate()
        real_rate = (annual_return_rate / 100) - inflation
        
        future_value = initial_amount * ((1 + real_rate) ** years)
        
        return (f"En {years} años, una inversión de ${initial_amount:,.2f} con un retorno anual del {annual_return_rate}% "
                f"(ajustado por una inflación estimada del {inflation*100}%) podría valer aproximadamente ${future_value:,.2f} en dinero de hoy.")
    except Exception as e:
        return f"Error estimando el crecimiento de la inversión: {e}"
