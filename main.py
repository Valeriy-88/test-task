import argparse
import json
import os
from abc import ABC, abstractmethod
from collections import Counter
from datetime import datetime
from typing import Any, Dict, List, Optional

from tabulate import tabulate


def is_valid_file(file):
    if not os.path.isfile(file):
        raise argparse.ArgumentTypeError(f"Файл не существует: {file}")
    return file


def valid_date(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"Неправильный формат даты: {date_str}. Ожидается YYYY-MM-DD"
        )


def setup_parser():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--file",
        nargs="+",
        type=is_valid_file,
        required=True,
        help="Список файлов (минимум 1 файл)",
    )
    parser.add_argument("--report", help="Название отчета")
    parser.add_argument("--date", type=valid_date, help="Дата отчета")

    return parser


class CheckDate(ABC):
    @abstractmethod
    def date_check(self, date_str: str) -> bool:
        pass


class ListEndpoint(ABC):
    @abstractmethod
    def list_endpoint(self, data: List[Dict[str, Any]]) -> List[str]:
        pass


class CountEndpoint(ABC):
    @abstractmethod
    def count_data(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        pass


class AvgEndpointTime(ABC):
    @abstractmethod
    def avg_response(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        pass


class DateRule(CheckDate):
    def __init__(self, date_str: Optional[str] = None):
        self.date_str = date_str

    def date_check(self, date_str: str) -> bool:
        return bool(date_str)


class ListEndpointRule(ListEndpoint):
    def list_endpoint(self, data: list[dict[str, Any]]) -> list:
        set_url = set(line["url"] for line in data)
        scroll_endpoints = list(set_url)
        scroll_endpoints.sort()
        return scroll_endpoints


class CountRequestRule(CountEndpoint):
    def count_data(self, data: list[dict[str, Any]]):
        count_urls = Counter(line["url"] for line in data)
        sorted_endpoints = sorted(count_urls.keys())

        count_endpoints = {}
        for endpoint in sorted_endpoints:
            count_endpoints[endpoint] = count_urls[endpoint]

        return count_endpoints


class AverageResponseTimeRule(AvgEndpointTime):
    def avg_response(self, data):
        time_response = {}
        for line in data:
            url = line["url"]
            if url not in time_response:
                time_response[url] = {"count": 0, "response_time": 0}
            time_response[url]["count"] += 1
            time_response[url]["response_time"] += line["response_time"]

        avg_endpoint = {}
        for url, data in sorted(time_response.items()):
            avg_time = data["response_time"] / data["count"]
            avg_endpoint[url] = round(avg_time, 3)

        return avg_endpoint


class ReportData:
    def __init__(self):
        self.checkup_date: Optional[CheckDate] = None
        self.scroll_endpoint: Optional[ListEndpoint] = None
        self.count_endpoint: Optional[CountEndpoint] = None
        self.avg_response_time: Optional[AvgEndpointTime] = None

    def set_check_date(self, checker: CheckDate):
        self.checkup_date = checker

    def set_list_endpoint(self, endpoints: ListEndpoint):
        self.scroll_endpoint = endpoints

    def set_count_endpoint(self, count: CountEndpoint):
        self.count_endpoint = count

    def set_avg_response(self, avg: AvgEndpointTime):
        self.avg_response_time = avg

    def analyze_files(self, files: list[str]) -> Dict[str, Any]:
        total_result = {
            "handler": [],
            "total": Counter(),
            "avg_response_time": {}
        }
        for file in files:
            with open(file) as f:
                data = [json.loads(line) for line in f if line.strip()]

            if self.checkup_date.date_check(args.date):
                data = [
                    item
                    for item in data
                    if datetime.strptime(
                        item.get("@timestamp", 0), "%Y-%m-%dT%H:%M:%S%z"
                    ).date()
                    == args.date
                ]

            endpoints = self.scroll_endpoint.list_endpoint(data)
            counts = self.count_endpoint.count_data(data)
            avg_times = self.avg_response_time.avg_response(data)

            total_result["handler"] = endpoints

            for endpoint, count in counts.items():
                total_result["total"][endpoint] += count

            for endpoint, avg_time in avg_times.items():
                if endpoint not in total_result["avg_response_time"]:
                    total_result["avg_response_time"][endpoint] = 0
                total_result["avg_response_time"][endpoint] += avg_time

            total_result["total"] = dict(sorted(total_result["total"].items()))

        return total_result


if __name__ == "__main__":
    result = ReportData()
    result.set_check_date(DateRule())
    result.set_list_endpoint(ListEndpointRule())
    result.set_count_endpoint(CountRequestRule())
    result.set_avg_response(AverageResponseTimeRule())

    parser = setup_parser()
    args = parser.parse_args()

    data_user = result.analyze_files(args.file)

    all_data = {
        endpoint: (
            index,
            data_user["total"][endpoint],
            data_user["avg_response_time"][endpoint],
        )
        for index, endpoint in enumerate(data_user["handler"])
    }
    sorted_by = dict(sorted(all_data.items(), key=lambda x: x[1][1], reverse=True))

    answer = [
        [
            str(sorted_by[item][0]),
            item,
            str(sorted_by[item][1]),
            str(sorted_by[item][2])
        ]
        for item in sorted_by
    ]
    headers = ["№", "handler", "total", "avg_response_time"]
    print(tabulate(answer, headers=headers))
