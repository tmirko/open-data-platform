from pathlib import Path

from dagster import AssetSpec, AutomationCondition, Definitions, definitions, load_from_defs_folder, multiprocess_executor

# Automation (ADR-0003): eager, looking through virtual assets (dbt views) to what they read, but only once the
# assets it reads directly exist, since looking through a view does not create it.
EAGER = (AutomationCondition.eager().resolve_through_virtual() & ~AutomationCondition.any_deps_missing()).with_label("eager")
# For unpartitioned assets over monthly ones (views, the report export): runs without waiting for every month to exist.
EAGER_OVER_MONTHS = (
    AutomationCondition.eager().without(~AutomationCondition.any_deps_missing()).resolve_through_virtual().with_label("eager_over_months")
)


def with_default_automation(spec: AssetSpec) -> AssetSpec:
    """Every asset's automation unless it sets its own or is tagged to run by hand."""
    if spec.automation_condition is not None or spec.tags.get("automation") == "manual":
        return spec
    return spec.replace_attributes(automation_condition=EAGER_OVER_MONTHS if spec.is_virtual else EAGER)


@definitions
def defs():
    return Definitions.merge(
        load_from_defs_folder(path_within_project=Path(__file__).parent).map_resolved_asset_specs(func=with_default_automation),
        Definitions(executor=multiprocess_executor.configured({"max_concurrent": 1})),
    )
