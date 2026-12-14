import dagster as dg

MONTHLY = dg.MonthlyPartitionsDefinition(start_date="2024-01", fmt="%Y-%m")

# Every asset's automation (ADR-0003): eager, looking through virtual assets (dbt views) to what they read.
EAGER = dg.AutomationCondition.eager().resolve_through_virtual()


@dg.template_var
def monthly_partitions() -> dg.PartitionsDefinition:
    """The months of RTR-Netztest exports, for dbt models tagged `monthly`."""
    return MONTHLY


@dg.template_var
def eager() -> dg.AutomationCondition:
    """The default automation condition for dbt models and seeds (ADR-0003)."""
    return EAGER
