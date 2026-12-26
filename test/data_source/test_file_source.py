#  Copyright (c) 2023 BlackRock, Inc.
#  All Rights Reserved.

import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, Mock

import pandas as pd

from ingen.data_source.file_source import FileSource


class TestFileSource(unittest.TestCase):

    def setUp(self):
        self._src = {
            'id': 'open_lot_file',
            'type': 'file',
            'file_type': 'delimited_file',
            'delimiter': '|',
            'file_path': 'test',
            'skip_header_size': 1,
            'skip_trailer_size': 1,
            'columns': ['col1', 'col2']

        }
        self.params_map = {'query_params': {'table_name': 'positions'}, 'infile': {}}
        self.source = FileSource(self._src, self.params_map)

    @patch('ingen.data_source.file_source.ReaderFactory')
    def test_source_fetch(self, mock_reader_factory):
        fileReader = Mock()
        fileReader.read.return_value = pd.DataFrame()
        mock_reader_factory.get_reader.return_value = fileReader
        result = self.source.fetch()
        pd.testing.assert_frame_equal(result, pd.DataFrame())

    def test_fetch_validation(self):
        config = {
            'src_data_checks': [
                {'src_col_name': 'cusip',
                 'validations': [
                     {'type': 'expect_column_values_to_be_of_type', 'severity': 'critical', 'args': ['str']},
                 ]
                 }
            ]
        }
        params_map = {'query_params': {'table_name': 'positions'}, 'infile': {}}

        source = FileSource(config, params_map)
        expected = source.fetch_validations()
        self.assertEqual(config.get('src_data_checks'), expected)

    def test_named_infile_override_keeps_other_sources_date_interpolation(self):
        with TemporaryDirectory() as directory:
            directory = Path(directory)
            (directory / 'positions_20260102.csv').write_text('value\n17\n', encoding='utf-8')
            accounts = directory / 'accounts_override.csv'
            accounts.write_text('value\n42\n', encoding='utf-8')
            params = {'run_date': date(2026, 1, 2), 'infile': {'accounts': str(accounts)}}
            config = {'type': 'file', 'file_type': 'delimited_file', 'use_infile': True, 'delimiter': ','}
            positions = FileSource(dict(config, id='positions',
                                        file_path=str(directory / 'positions_$date(%Y%m%d).csv')), params)
            overridden = FileSource(dict(config, id='accounts', file_path='unused.csv'), params)

            self.assertEqual(overridden.fetch()['value'].tolist(), [42])
            self.assertEqual(positions.fetch()['value'].tolist(), [17])


if __name__ == '__main__':
    unittest.main()
