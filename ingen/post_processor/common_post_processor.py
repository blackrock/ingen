import logging
import pandas as pd

log = logging.getLogger(__name__)

def pivot_to_dynamic_columns(dataframe, config):
    """
    Converts a dataframe with dynamic attributes to a wide format by pivoting based on
    a specified column and value. It replaces NaN values with empty strings and retains
    rows without dynamic attributes.

    The function automatically uses all columns except the pivot and value columns as
    the index for the pivoting operation. Static rows (those without dynamic attributes)
    are preserved in the output.

    :param dataframe: The input DataFrame containing dynamic attributes.
    :param config: A dictionary containing 'pivot_col' (column to pivot) and
                   'value_col' (column containing values to fill).
    :return: A pivoted DataFrame with dynamic columns, NaN replaced with empty strings.
    """
    pivot_col = config.get('pivot_col')
    if pivot_col not in dataframe.columns:
        raise KeyError(f"Column {pivot_col} not found.")

    value_col = config.get('value_col')
    if value_col not in dataframe.columns:
        raise KeyError(f"Column {value_col} not found.")

    dataframe = dataframe.applymap(lambda x: '' if pd.isna(x) or (isinstance(x, str) and x.strip() == '') else x)
    dynamic_rows = dataframe[dataframe[pivot_col] != '']
    static_rows = dataframe[dataframe[pivot_col] == '']

    index_cols = [col for col in dynamic_rows.columns if col not in [pivot_col, value_col]]
    df_pivot = dynamic_rows.pivot_table(index=index_cols, columns=pivot_col, values=value_col, aggfunc='first').reset_index()

    df_pivot.columns.name = None
    df_pivot = df_pivot.rename_axis(None, axis=1)

    if not static_rows.empty:
        static_rows = static_rows.drop([pivot_col, value_col], axis=1).drop_duplicates()
        df_pivot = pd.merge(df_pivot, static_rows, on=index_cols, how='outer')
    return df_pivot

def _extract_typed_value(value):
    """
    Extract scalar value from a typed-value dict (e.g. {"stringValue": "x"}
    or {"numberValue": 5}). Returns the raw value if not a typed dict.
    """
    if isinstance(value, dict):
        for typed_value_key in ('stringValue', 'numberValue', 'boolValue', 'integerValue', 'doubleValue'):
            if typed_value_key in value:
                return value[typed_value_key]
    return value

def expand_metadata(dataframe, config):
    """
    Expands a dict-valued column into individual columns, extracting typed values
    from Protobuf-style wrappers (e.g. {"stringValue": "x"} -> "x").

    :param dataframe: The input DataFrame containing a dict-valued column.
    :param config: A dictionary containing:
        - 'source_column': name of the dict-valued column to expand
        - 'drop_source' (optional): whether to drop the source column after expansion (default: True)
    :return: DataFrame with the dict column expanded into individual columns.
    """
    source_column = config.get('source_column')
    if source_column not in dataframe.columns:
        raise KeyError(f"Column '{source_column}' not found in dataframe.")

    drop_source = config.get('drop_source', True)

    # Discover all keys across all rows
    discovered_keys = set()
    for cell_value in dataframe[source_column].dropna():
        if isinstance(cell_value, dict):
            discovered_keys.update(cell_value.keys())

    # Check for conflicts between discovered keys and existing columns
    existing_columns = set(dataframe.columns) - {source_column}
    conflicting_keys = discovered_keys & existing_columns
    if conflicting_keys:
        raise KeyError(f"Metadata keys {sorted(conflicting_keys)} conflict with existing dataframe columns.")

    # Create a column for each discovered key with typed values extracted
    for discovered_key in sorted(discovered_keys):
        dataframe[discovered_key] = dataframe[source_column].apply(
            lambda cell, dk=discovered_key: _extract_typed_value(cell.get(dk)) if isinstance(cell, dict) else None
        )
        log.info(f"Expanded metadata key '{discovered_key}' from column '{source_column}'")

    if drop_source:
        dataframe = dataframe.drop(columns=[source_column])

    log.info(f"Expanded {len(discovered_keys)} keys from '{source_column}': {sorted(discovered_keys)}")
    return dataframe