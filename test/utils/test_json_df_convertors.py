#  Copyright (c) 2023 BlackRock, Inc.
#  All Rights Reserved.

import unittest

import pandas as pd

from ingen.utils.json_df_convertors import pandas_normalize


class TestJsonDfConvertors(unittest.TestCase):
    def test_pandas_normalize_with_data_key_only(self):
        responses = [
            {"id": 1, "name": "alpha", "extra": "ignore"},
            {"id": 2, "name": "beta", "extra": "ignore"},
        ]
        result = pandas_normalize(responses, data_node=None, data_key=["id", "name"])
        expected = pd.DataFrame({"id": [1, 2], "name": ["alpha", "beta"]})
        pd.testing.assert_frame_equal(result, expected)

    def test_pandas_normalize_with_meta_only(self):
        responses = [
            {
                "org": "acme",
                "parent": {"code": "A1"},
                "items": [{"id": 10}, {"id": 20}],
            }
        ]
        result = pandas_normalize(
            responses,
            data_node=["items"],
            data_key=None,
            meta=["org", ["parent", "code"]],
        )
        expected = pd.DataFrame(
            {"org": ["acme", "acme"], "parent.code": ["A1", "A1"]}
        )
        pd.testing.assert_frame_equal(result, expected)

    def test_pandas_normalize_with_data_key_and_meta(self):
        responses = [
            {
                "org": "acme",
                "items": [{"id": 10, "extra": "x"}, {"id": 20, "extra": "y"}],
            }
        ]
        result = pandas_normalize(
            responses,
            data_node=["items"],
            data_key=["id"],
            meta=["org"],
        )
        expected = pd.DataFrame({"id": [10, 20], "org": ["acme", "acme"]})
        pd.testing.assert_frame_equal(result, expected)

    def test_pandas_normalize_with_neither_data_key_nor_meta(self):
        responses = [{"id": 1, "name": "alpha"}]
        result = pandas_normalize(responses, data_node=None, data_key=None, meta=None)
        expected = pd.DataFrame({"id": [1], "name": ["alpha"]})
        pd.testing.assert_frame_equal(result, expected)

    def test_pandas_normalize_empty_responses(self):
        result = pandas_normalize([], data_node=None, data_key=["id"])
        self.assertTrue(result.empty)


if __name__ == "__main__":
    unittest.main()
