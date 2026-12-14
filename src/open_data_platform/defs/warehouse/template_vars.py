import dagster as dg

MONTHLY = dg.MonthlyPartitionsDefinition(start_date="2024-01", fmt="%Y-%m")

# Automation (ADR-0003): eager, looking through virtual assets (dbt views) to what they read, but only once the
# assets it reads directly exist, since looking through a view does not create it.
EAGER = dg.AutomationCondition.eager().resolve_through_virtual() & ~dg.AutomationCondition.any_deps_missing()
# For unpartitioned assets over monthly ones (views, the report export): runs without waiting for every month to exist.
EAGER_OVER_MONTHS = dg.AutomationCondition.eager().without(~dg.AutomationCondition.any_deps_missing()).resolve_through_virtual()


@dg.template_var
def monthly_partitions() -> dg.PartitionsDefinition:
    """The months of RTR-Netztest exports, for dbt models tagged `monthly`."""
    return MONTHLY


@dg.template_var
def eager() -> dg.AutomationCondition:
    """The default automation condition for dbt models and seeds (ADR-0003)."""
    return EAGER


@dg.template_var
def eager_view() -> dg.AutomationCondition:
    """The automation condition for dbt views (ADR-0003)."""
    return EAGER_OVER_MONTHS
