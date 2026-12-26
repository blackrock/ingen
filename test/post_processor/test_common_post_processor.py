import unittest

import numpy as np
import pandas as pd

from ingen.post_processor.common_post_processor import pivot_to_dynamic_columns, expand_metadata


class TestCommonPostProcessors(unittest.TestCase):

    def test_pivot_to_dynamic_columns(self):
        data = {
            'model_id': [1, 1, 2, 2, 3],
            'name': ['TEST_1', 'TEST_1', 'TEST_2', 'TEST_2', 'TEST_3'],
            'defn_name': ['RISK_PROFILE', 'REGION', 'RISK_PROFILE', 'REGION', np.nan],
            'defn_value': ['Aggressive', 'US', 'Conservative', 'EMEA', np.nan]
        }
        dataframe = pd.DataFrame(data)

        # Expected output DataFrame after transformation
        expected_data = {
            'model_id': [1, 2, 3],
            'name': ['TEST_1', 'TEST_2', 'TEST_3'],
            'RISK_PROFILE': ['Aggressive', 'Conservative', np.nan],
            'REGION': ['US', 'EMEA', np.nan]
        }
        expected_df = pd.DataFrame(expected_data)
        param = {
            'pivot_col': 'defn_name',
            'value_col': 'defn_value'
        }

        result_df = pivot_to_dynamic_columns(dataframe, param)
        expected_df = expected_df.sort_index(axis=1)
        result_df = result_df.sort_index(axis=1)
        pd.testing.assert_frame_equal(result_df, expected_df)

    def test_pivot_with_missing_values(self):
        data = {
            'model_id': ['1', '1', '2', '2', '3', '3', '4'],
            'name': ['MODEL_1', 'MODEL_1', 'MODEL_2', 'MODEL_2', 'MODEL_3', 'MODEL_3', 'MODEL_4'],
            'defn_name': ['RISK_PROFILE', 'REGION', 'RISK_PROFILE', 'REGION', 'RISK_PROFILE', np.nan, 'REGION'],
            'defn_value': ['Aggressive', 'US', 'Conservative', 'AUS', 'Moderate', np.nan, 'EMEA']
        }
        dataframe = pd.DataFrame(data)

        # Expected output after transformation
        expected_data = {
            'model_id': ['1', '2', '3', '4'],
            'name': ['MODEL_1', 'MODEL_2', 'MODEL_3', 'MODEL_4'],
            'RISK_PROFILE': ['Aggressive', 'Conservative', 'Moderate', np.nan],
            'REGION': ['US', 'AUS', np.nan, 'EMEA']
        }
        expected_df = pd.DataFrame(expected_data)

        param = {
            'pivot_col': 'defn_name',
            'value_col': 'defn_value'
        }

        result_df = pivot_to_dynamic_columns(dataframe, param)
        expected_df = expected_df.sort_index(axis=1)
        result_df = result_df.sort_index(axis=1)
        pd.testing.assert_frame_equal(result_df, expected_df)

    def test_pivot_to_dynamic_columns_with_missing_values(self):
        data = {
            'model_id': ['1', '1', '2', '2'],
            'name': ['MODEL_1', 'MODEL_1', 'MODEL_2', 'MODEL_2'],
            'defn_value': ['Aggressive', 'US', 'Conservative', 'EMEA']  # 'defn_name' is missing
        }
        dataframe = pd.DataFrame(data)

        config = {
            'pivot_col': 'defn_name',
            'value_col': 'defn_value'
        }

        try:
            # Attempt to call the function with a missing 'defn_name' column
            pivot_to_dynamic_columns(dataframe, config)
        except KeyError as e:
            assert str(e) == "'Column defn_name not found.'"

    def test_pivot_to_dynamic_columns_with_missing_value_col(self):
        data = {
            'model_id': ['1', '1', '2', '2'],
            'name': ['MODEL_1', 'MODEL_1', 'MODEL_2', 'MODEL_2'],
            'defn_name': ['RISK_PROFILE', 'REGION', 'RISK_PROFILE', 'REGION'],
        }
        dataframe = pd.DataFrame(data)

        config = {
            'pivot_col': 'defn_name',
            'value_col': 'defn_value'
        }

        try:
            # Attempt to call the function with a missing 'defn_value' column
            pivot_to_dynamic_columns(dataframe, config)
        except KeyError as e:
            assert str(e) == "'Column defn_value not found.'"

    def test_expand_metadata_extracts_typed_values(self):
        data = {
            'id': ['1001', '1002'],
            'name': ['Growth', 'Balanced'],
            'metadata': [
                {
                    'ADVISORY_FEE': {'numberValue': 30000},
                    'AW_BUILDING_BLOCK': {'stringValue': 'Y'}
                },
                {
                    'ADVISORY_FEE': {'numberValue': 10000},
                    'AW_BUILDING_BLOCK': {'stringValue': 'N'}
                }
            ]
        }
        dataframe = pd.DataFrame(data)
        config = {'source_column': 'metadata'}
        result = expand_metadata(dataframe, config)

        expected = pd.DataFrame({
            'id': ['1001', '1002'],
            'name': ['Growth', 'Balanced'],
            'ADVISORY_FEE': [30000, 10000],
            'AW_BUILDING_BLOCK': ['Y', 'N']
        })
        pd.testing.assert_frame_equal(result, expected)

    def test_expand_metadata_keeps_source_column_when_configured(self):
        data = {
            'id': ['1001'],
            'metadata': [{'RISK': {'stringValue': 'HIGH'}}]
        }
        dataframe = pd.DataFrame(data)
        config = {'source_column': 'metadata', 'drop_source': False}
        result = expand_metadata(dataframe, config)

        self.assertIn('metadata', result.columns)
        self.assertIn('RISK', result.columns)
        self.assertEqual(result['RISK'].iloc[0], 'HIGH')

    def test_expand_metadata_raises_on_missing_column(self):
        dataframe = pd.DataFrame({'id': ['1001']})
        config = {'source_column': 'metadata'}
        with self.assertRaises(KeyError):
            expand_metadata(dataframe, config)

    def test_expand_metadata_handles_none_values(self):
        data = {
            'id': ['1001', '1002'],
            'metadata': [
                {'FEE': {'numberValue': 100}},
                None
            ]
        }
        dataframe = pd.DataFrame(data)
        config = {'source_column': 'metadata'}
        result = expand_metadata(dataframe, config)

        self.assertEqual(result['FEE'].iloc[0], 100)
        self.assertTrue(pd.isna(result['FEE'].iloc[1]))


    def test_expand_metadata_raises_on_column_conflict(self):
        data = {
            'id': ['1001'],
            'name': ['Growth'],
            'metadata': [
                {'name': {'stringValue': 'Conflict'}, 'FEE': {'numberValue': 100}}
            ]
        }
        dataframe = pd.DataFrame(data)
        config = {'source_column': 'metadata'}
        with self.assertRaises(KeyError):
            expand_metadata(dataframe, config)

    def test_expand_metadata_rejects_a_key_matching_the_source_column(self):
        metadata = {'metadata': {'stringValue': 'collision'}, 'z': {'numberValue': 7}}
        for drop_source in (True, False):
            with self.subTest(drop_source=drop_source):
                dataframe = pd.DataFrame({'id': ['1001'], 'metadata': [metadata]})
                config = {'source_column': 'metadata', 'drop_source': drop_source}

                with self.assertRaisesRegex(KeyError, 'metadata.*conflict'):
                    expand_metadata(dataframe, config)

                pd.testing.assert_frame_equal(
                    dataframe, pd.DataFrame({'id': ['1001'], 'metadata': [metadata]}))


if __name__ == '__main__':
    unittest.main()
