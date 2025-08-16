import argparse

import pytest
import os
import json
from unittest.mock import patch, mock_open
from datetime import datetime
from main import (
    is_valid_file,
    valid_date,
    setup_parser,
    DateRule,
    ListEndpointRule,
    CountRequestRule,
    AverageResponseTimeRule,
    ReportData
)


@pytest.fixture
def input_value():
    data = [
        {"@timestamp": "2025-06-22T13:57:34+00:00", "status": 200, "url": "/api/context/...", "response_time": 0.04, "http_user_agent": "..."},
        {"@timestamp": "2025-06-22T13:57:34+00:00", "status": 200, "url": "/api/homeworks/...", "response_time": 0.056, "http_user_agent": "..."},
        {"@timestamp": "2025-06-23T13:57:34+00:00", "status": 200, "url": "/api/context/...", "response_time": 0.04, "http_user_agent": "..."},
        {"@timestamp": "2025-07-22T13:57:34+00:00", "status": 200, "url": "/api/specializations/...", "response_time": 0.044, "http_user_agent": "..."},
    ]
    return data


def test_is_valid_file():
    new_file = "example1.log"
    assert is_valid_file(new_file) == new_file

    with pytest.raises(argparse.ArgumentTypeError):
        is_valid_file('exampl.txt')


def test_valid_date():
    assert valid_date('2025-06-22') == datetime(2025, 0o6, 22).date()

    with pytest.raises(argparse.ArgumentTypeError):
        valid_date('2025-02-31')


def test_setup_parser():
    parser = setup_parser()
    args = parser.parse_args(['--file', 'example1.log'])
    assert args.file == ['example1.log']

    args = parser.parse_args(['--file', 'example1.log', 'example2.log'])
    assert args.file == ['example1.log', 'example2.log']

    args = parser.parse_args(['--file', 'example1.log', '--date', '2025-06-22'])
    assert args.date == datetime(2025, 0o6, 22).date()

    with pytest.raises(SystemExit):
        parser.parse_args([])


def test_date_rule():
    rule = DateRule()
    assert rule.date_check('2025-06-22') is True
    assert rule.date_check(None) is False


def test_list_endpoint_rule(input_value):
    list_rule = ListEndpointRule()
    data = input_value
    answer = list_rule.list_endpoint(data)
    assert sorted(answer) == [
        '/api/context/...',
        '/api/homeworks/...',
        '/api/specializations/...'
    ]


def test_count_request_rule(input_value):
    count_rule = CountRequestRule()
    data = input_value
    answer = count_rule.count_data(data)
    assert answer == {
        '/api/context/...': 2,
        '/api/homeworks/...': 1,
        '/api/specializations/...': 1
    }


def test_average_response_time_rule(input_value):
    avg_rule = AverageResponseTimeRule()
    data = input_value
    answer = avg_rule.avg_response(data)
    assert answer == {
        '/api/context/...': 0.04,
        '/api/homeworks/...': 0.056,
        '/api/specializations/...': 0.044
    }


def test_report_data(input_value):
    report = ReportData()
    report.set_check_date(DateRule())
    report.set_list_endpoint(ListEndpointRule())
    report.set_count_endpoint(CountRequestRule())
    report.set_avg_response(AverageResponseTimeRule())

    data = input_value
    json_data = '\n'.join(json.dumps(item) for item in data)
    with patch('builtins.open', mock_open(read_data=json_data)):
        result = report.analyze_files(['test.log'])

    assert sorted(result['handlers']) == [
        '/api/context/...',
        '/api/homeworks/...',
        '/api/specializations/...'
    ]
    assert result['total'] == {
        '/api/context/...': 2,
        '/api/homeworks/...': 1,
        '/api/specializations/...': 1
    }
    assert result['avg_response_time'] == {
        '/api/context/...': 0.04,
        '/api/homeworks/...': 0.056,
        '/api/specializations/...': 0.044
    }


def test_date_filter(input_value):
    report = ReportData()
    report.set_check_date(DateRule())
    report.set_list_endpoint(ListEndpointRule())
    report.set_count_endpoint(CountRequestRule())
    report.set_avg_response(AverageResponseTimeRule())

    data = input_value
    json_data = '\n'.join(json.dumps(item) for item in data)
    with patch('builtins.open', mock_open(read_data=json_data)):
        with patch(
                'main.args', argparse.Namespace(
                    date=datetime(2025, 0o6, 22).date()
                )
        ):
            result = report.analyze_files(['test.log'])

    assert sorted(result['handlers']) == [
        '/api/context/...',
        '/api/homeworks/...',
        '/api/specializations/...'
    ]
    assert result['total'] == {
        '/api/context/...': 2,
        '/api/homeworks/...': 1,
        '/api/specializations/...': 1
    }
    assert result['avg_response_time'] == {
        '/api/context/...': 0.04,
        '/api/homeworks/...': 0.056,
        '/api/specializations/...': 0.044
    }
