#  Copyright (c) 2023 BlackRock, Inc.
#  All Rights Reserved.

import asyncio
import unittest
from unittest.mock import patch, MagicMock

from aiohttp import BasicAuth

from ingen.utils.app_http.auth import basic_auth_handler, AuthResult
from ingen.utils.app_http.http_request import HTTPRequest
from ingen.utils.app_http.aiohttp_retry import HTTPResponse
from ingen.utils.app_http.http_util import execute_requests
from ingen.utils.app_http.success_criterias import get_criteria_by_name, DEFAULT_STATUS_CRITERIA_OPTIONS


class AsyncSessionMock(MagicMock):
    async def __aenter__(self):
        return self.aenter

    async def __aexit__(self, *args):
        pass


class AsyncContextManagerMock(MagicMock):

    async def __aenter__(self):
        return self.aenter

    async def __aexit__(self, *args):
        pass



class MyTestCase(unittest.TestCase):

    def setUp(self) -> None:
        self.auth = {'username': 'user', 'pwd': 'pwd', 'type': 'BasicAuth'}
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.request_params = {
            'retries': 2,
            'interval': 1,
            'interval_increment': 2,
            'success_criteria': get_criteria_by_name('status_criteria'),
            'criteria_options': DEFAULT_STATUS_CRITERIA_OPTIONS
        }

    def tearDown(self) -> None:
        self.loop.close()

    @patch('ingen.utils.app_http.auth.properties')
    def test_basic_auth(self, mock_properties):
        auth_config = {
            'type': 'BasicAuth',
            'username': 'username',
            'pwd': 'password'
        }
        mock_properties.get_property.return_value = 'username'
        result = basic_auth_handler(auth_config)
        self.assertIsInstance(result, AuthResult)
        self.assertIsInstance(result.auth, BasicAuth)

    @patch('ingen.utils.app_http.http_util.http_retry_request')
    def test_single_request(self, mock_http_retry_request):
        requests = [HTTPRequest(url="www.test-url.com", method="GET")]
        response_body = {
            'name': 'Amit',
            'age': 32
        }
        empty_headers = dict()
        http_response = HTTPResponse(200, empty_headers, response_body)
        expected_response = [response_body]

        # The mock should return a coroutine that resolves to the HTTPResponse
        async def mock_response(*args, **kwargs):
            return http_response

        mock_http_retry_request.side_effect = mock_response

        parsed_data = execute_requests(requests, self.request_params)
        self.assertListEqual(expected_response, parsed_data)

    @patch('ingen.utils.app_http.http_util.http_retry_request')
    def test_multiple_requests(self, mock_http_retry_request):
        requests = [
            HTTPRequest(url="www.test-url.com", method="GET"),
            HTTPRequest(url="www.test-url2.com", method="GET")
        ]
        response_json_1 = {
            'name': 'Amit',
            'age': '31'
        }
        response_json_2 = {
            'name': 'Kali',
            'age': '30'
        }
        http_response_1 = HTTPResponse(200, dict(), response_json_1)
        http_response_2 = HTTPResponse(200, dict(), response_json_2)

        expected_responses = [response_json_1, response_json_2]

        # The mock should return coroutines that resolve to HTTPResponse objects
        responses = [http_response_1, http_response_2]
        response_index = 0

        async def mock_response(*args, **kwargs):
            nonlocal response_index
            result = responses[response_index]
            response_index += 1
            return result

        mock_http_retry_request.side_effect = mock_response

        parsed_data = execute_requests(requests, self.request_params)
        self.assertListEqual(expected_responses, parsed_data)

    def _execute_with_one_failing_request(self, mock_http_retry_request, ignore_failure):
        requests = [
            HTTPRequest(url="www.test-url.com", method="GET"),
            HTTPRequest(url="www.unreachable-url.com", method="GET")
        ]

        async def mock_response(session, method, url, **kwargs):
            if url == "www.unreachable-url.com":
                raise ConnectionError("Cannot connect to host")
            return HTTPResponse(200, dict(), {'name': 'Amit'})

        mock_http_retry_request.side_effect = mock_response
        return execute_requests(requests, {**self.request_params, 'ignore_failure': ignore_failure})

    @patch('ingen.utils.app_http.http_util.http_retry_request')
    def test_request_error_raises_when_failures_are_not_ignored(self, mock_http_retry_request):
        with self.assertRaisesRegex(Exception, "Failure in executing requests."):
            self._execute_with_one_failing_request(mock_http_retry_request, ignore_failure=False)

    @patch('ingen.utils.app_http.http_util.http_retry_request')
    def test_request_error_is_skipped_when_failures_are_ignored(self, mock_http_retry_request):
        parsed_data = self._execute_with_one_failing_request(mock_http_retry_request, ignore_failure=True)
        self.assertListEqual([{'name': 'Amit'}], parsed_data)


if __name__ == '__main__':
    unittest.main()
