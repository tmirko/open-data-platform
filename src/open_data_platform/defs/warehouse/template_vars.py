import dagster as dg

MONTHLY = dg.MonthlyPartitionsDefinition(start_date="2024-01", fmt="%Y-%m")


@dg.template_var
def monthly_partitions() -> dg.PartitionsDefinition:
    """The months of RTR-Netztest exports, for dbt models tagged `monthly`."""
    return MONTHLY
