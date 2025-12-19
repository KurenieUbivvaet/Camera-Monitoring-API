import asyncio
import aiohttp
import time
import statistics
import argparse
from collections import Counter
from datetime import datetime
import json
from typing import Dict, List, Tuple


class StressTester:
    def __init__(self, base_url: str, verbose: bool = False):
        """
        Инициализация тестера

        Args:
            base_url: Базовый URL сервера (например, http://localhost:8000)
            verbose: Вывод подробной информации
        """
        self.base_url = base_url.rstrip('/')
        self.verbose = verbose
        self.results = {}

    async def test_endpoint(self, endpoint: str, method: str = 'GET',
                            payload: Dict = None, headers: Dict = None) -> Tuple[float, int, str]:
        """
        Тестирование одного запроса к endpoint

        Returns:
            (время_ответа_сек, статус_код, текст_ошибки)
        """
        url = f"{self.base_url}{endpoint}"
        start_time = time.time()

        try:
            async with aiohttp.ClientSession() as session:
                if method == 'GET':
                    async with session.get(url, headers=headers, timeout=30) as response:
                        response_text = await response.text()
                        status = response.status
                elif method == 'POST' and payload:
                    async with session.post(url, json=payload, headers=headers, timeout=30) as response:
                        response_text = await response.text()
                        status = response.status
                else:
                    return 0, 0, "Unsupported method"

                end_time = time.time()
                response_time = end_time - start_time

                if self.verbose and status != 200:
                    print(f"{endpoint} - Status {status}")

                return response_time, status, ""

        except asyncio.TimeoutError:
            end_time = time.time()
            return end_time - start_time, 0, "Timeout"
        except Exception as e:
            end_time = time.time()
            return end_time - start_time, 0, str(e)

    async def concurrent_test(self, endpoint: str, num_requests: int,
                              concurrency: int, method: str = 'GET') -> Dict:
        """
        Параллельное тестирование endpoint

        Returns:
            Словарь с результатами теста
        """
        print(f"\nТестирую {endpoint} ({num_requests} запросов, {concurrency} параллельно)")

        # Создаем семафор для ограничения параллелизма
        semaphore = asyncio.Semaphore(concurrency)
        results = []
        status_codes = Counter()
        errors = Counter()

        async def make_request(request_id: int):
            async with semaphore:
                if self.verbose:
                    print(f"  → Запрос #{request_id} к {endpoint}")

                response_time, status, error = await self.test_endpoint(endpoint, method)

                results.append(response_time)
                if status > 0:
                    status_codes[status] += 1
                if error:
                    errors[error] += 1

                return response_time, status, error

        # Создаем задачи
        start_time = time.time()
        tasks = [make_request(i) for i in range(num_requests)]
        all_results = await asyncio.gather(*tasks)
        end_time = time.time()

        # Анализируем результаты
        successful_requests = sum(1 for _, status, _ in all_results if status == 200)
        failed_requests = num_requests - successful_requests

        # Рассчитываем статистику
        if results:
            stats = {
                'endpoint': endpoint,
                'total_requests': num_requests,
                'concurrency': concurrency,
                'total_time': end_time - start_time,
                'requests_per_second': num_requests / (end_time - start_time),
                'successful': successful_requests,
                'failed': failed_requests,
                'success_rate': (successful_requests / num_requests * 100) if num_requests > 0 else 0,
                'avg_response_time': statistics.mean(results),
                'min_response_time': min(results),
                'max_response_time': max(results),
                'median_response_time': statistics.median(results),
                'p95_response_time': statistics.quantiles(results, n=20)[18] if len(results) >= 20 else max(results),
                'status_codes': dict(status_codes),
                'errors': dict(errors),
                'timestamp': datetime.now().isoformat()
            }

            # Вывод результатов
            self.print_results(stats)

            return stats
        else:
            return {}

    def print_results(self, stats: Dict):
        """Вывод результатов теста"""
        print(f"\nРЕЗУЛЬТАТЫ ТЕСТА: {stats['endpoint']}")
        print("=" * 50)
        print(f"Всего запросов:      {stats['total_requests']}")
        print(f"Параллельных:        {stats['concurrency']}")
        print(f"Общее время:         {stats['total_time']:.2f} сек")
        print(f"Запросов в секунду:  {stats['requests_per_second']:.2f}")
        print(f"Успешных:            {stats['successful']} ({stats['success_rate']:.1f}%)")
        print(f"Неуспешных:          {stats['failed']}")
        print(f"Среднее время:       {stats['avg_response_time']:.3f} сек")
        print(f"Минимальное время:   {stats['min_response_time']:.3f} сек")
        print(f"Максимальное время:  {stats['max_response_time']:.3f} сек")
        print(f"Медиана:             {stats['median_response_time']:.3f} сек")
        print(f"95-й перцентиль:     {stats['p95_response_time']:.3f} сек")

        if stats['status_codes']:
            print(f"\nКоды ответов:")
            for code, count in stats['status_codes'].items():
                print(f"  {code}: {count}")

        if stats['errors']:
            print(f"\nОшибки:")
            for error, count in stats['errors'].items():
                print(f"  {error}: {count}")

        print("=" * 50)

    async def test_api_endpoints(self, num_requests: int = 100, concurrency: int = 10):
        """Тестирование всех API endpoint"""
        endpoints = [
            ('/api/servers', 'GET'),
            ('/status', 'GET'),
            ('/test', 'GET'),
        ]

        print("ЗАПУСК СТРЕСС-ТЕСТА API")
        print(f"Сервер: {self.base_url}")
        print(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        for endpoint, method in endpoints:
            try:
                result = await self.concurrent_test(endpoint, num_requests, concurrency, method)
                self.results[endpoint] = result

                # Пауза между тестами
                if endpoint != endpoints[-1][0]:
                    print("\n⏳ Пауза 3 секунды перед следующим тестом...")
                    await asyncio.sleep(3)

            except Exception as e:
                print(f"Ошибка тестирования {endpoint}: {e}")

    async def test_different_loads(self, endpoint: str = '/api/servers'):
        """Тестирование с разной нагрузкой"""
        print(f"\nТЕСТИРОВАНИЕ РАЗНОЙ НАГРУЗКИ: {endpoint}")
        print("=" * 60)

        load_scenarios = [
            (10, 1, "Низкая нагрузка (10 запросов, 1 параллельно)"),
            (50, 5, "Средняя нагрузка (50 запросов, 5 параллельно)"),
            (100, 10, "Высокая нагрузка (100 запросов, 10 параллельно)"),
            (200, 20, "Очень высокая нагрузка (200 запросов, 20 параллельно)"),
            (500, 50, "Экстремальная нагрузка (500 запросов, 50 параллельно)"),
        ]

        for num_requests, concurrency, description in load_scenarios:
            print(f"\n{description}")
            try:
                result = await self.concurrent_test(endpoint, num_requests, concurrency)
                self.results[f"{endpoint}_load_{num_requests}"] = result
                await asyncio.sleep(5)  # Пауза между сценариями
            except Exception as e:
                print(f"Ошибка: {e}")

    async def test_endurance(self, endpoint: str = '/api/servers', duration: int = 60):
        """Тест на выносливость (длительный тест)"""
        print(f"\nТЕСТ НА ВЫНОСЛИВОСТЬ: {endpoint} ({duration} секунд)")
        print("=" * 60)

        start_time = time.time()
        end_time = start_time + duration
        request_count = 0
        successful_count = 0
        response_times = []
        concurrency = 10

        semaphore = asyncio.Semaphore(concurrency)

        async def endurance_worker(worker_id: int):
            nonlocal request_count, successful_count
            while time.time() < end_time:
                async with semaphore:
                    response_time, status, _ = await self.test_endpoint(endpoint)
                    request_count += 1
                    if status == 200:
                        successful_count += 1
                        response_times.append(response_time)

                # Небольшая пауза между запросами одного воркера
                await asyncio.sleep(0.01)

        # Запускаем воркеры
        workers = [endurance_worker(i) for i in range(concurrency)]
        await asyncio.gather(*workers)

        # Результаты теста на выносливость
        actual_duration = time.time() - start_time

        if response_times:
            stats = {
                'test_type': 'endurance',
                'endpoint': endpoint,
                'duration_planned': duration,
                'duration_actual': actual_duration,
                'total_requests': request_count,
                'successful_requests': successful_count,
                'requests_per_second': request_count / actual_duration,
                'success_rate': (successful_count / request_count * 100) if request_count > 0 else 0,
                'avg_response_time': statistics.mean(response_times),
                'max_response_time': max(response_times),
                'min_response_time': min(response_times),
                'median_response_time': statistics.median(response_times)
            }

            print(f"\nРЕЗУЛЬТАТЫ ТЕСТА НА ВЫНОСЛИВОСТЬ")
            print("=" * 50)
            print(f"Планируемое время:   {duration} сек")
            print(f"Фактическое время:   {actual_duration:.2f} сек")
            print(f"Всего запросов:      {request_count}")
            print(f"Успешных запросов:   {successful_count} ({stats['success_rate']:.1f}%)")
            print(f"Запросов в секунду:  {stats['requests_per_second']:.2f}")
            print(f"Среднее время:       {stats['avg_response_time']:.3f} сек")
            print("=" * 50)

            self.results[f"{endpoint}_endurance"] = stats

    async def test_mixed_workload(self, duration: int = 120):
        """Тест смешанной нагрузки (разные endpoint одновременно)"""
        print(f"\nТЕСТ СМЕШАННОЙ НАГРУЗКИ ({duration} секунд)")
        print("=" * 60)

        endpoints = ['/api/servers', '/status', '/test']
        start_time = time.time()
        end_time = start_time + duration

        results = {endpoint: {'requests': 0, 'success': 0, 'times': []} for endpoint in endpoints}

        async def mixed_worker(endpoint: str, worker_id: int):
            while time.time() < end_time:
                response_time, status, _ = await self.test_endpoint(endpoint)
                results[endpoint]['requests'] += 1
                if status == 200:
                    results[endpoint]['success'] += 1
                    results[endpoint]['times'].append(response_time)
                await asyncio.sleep(0.1)

        # Запускаем воркеров для каждого endpoint
        workers = []
        for endpoint in endpoints:
            for i in range(3):  # 3 воркера на каждый endpoint
                workers.append(mixed_worker(endpoint, i))

        await asyncio.gather(*workers)

        # Вывод результатов
        print("\nРЕЗУЛЬТАТЫ СМЕШАННОЙ НАГРУЗКИ")
        print("=" * 50)

        for endpoint, data in results.items():
            if data['times']:
                avg_time = statistics.mean(data['times'])
                success_rate = (data['success'] / data['requests'] * 100) if data['requests'] > 0 else 0
                print(f"\n{endpoint}:")
                print(f"  Запросов: {data['requests']}")
                print(f"  Успешно: {data['success']} ({success_rate:.1f}%)")
                print(f"  Среднее время: {avg_time:.3f} сек")

        print("=" * 50)

    def save_results(self, filename: str = 'stress_test_results.json'):
        """Сохранение результатов в JSON файл"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"\n💾 Результаты сохранены в {filename}")

    def generate_report(self):
        """Генерация отчета о тестировании"""
        if not self.results:
            print("Нет результатов для отчета")
            return

        print("\n" + "=" * 60)
        print("ОТЧЕТ О СТРЕСС-ТЕСТИРОВАНИИ")
        print("=" * 60)
        print(f"Сервер: {self.base_url}")
        print(f"Дата тестирования: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Количество тестов: {len(self.results)}")

        # Находим самый быстрый и самый медленный endpoint
        fastest = None
        slowest = None

        for test_name, data in self.results.items():
            if 'avg_response_time' in data:
                if fastest is None or data['avg_response_time'] < fastest[1]:
                    fastest = (test_name, data['avg_response_time'])
                if slowest is None or data['avg_response_time'] > slowest[1]:
                    slowest = (test_name, data['avg_response_time'])

        if fastest and slowest:
            print(f"\n⚡ Самый быстрый: {fastest[0]} ({fastest[1]:.3f} сек)")
            print(f"🐌 Самый медленный: {slowest[0]} ({slowest[1]:.3f} сек)")

        # Общая статистика
        total_requests = 0
        successful_requests = 0

        for data in self.results.values():
            total_requests += data.get('total_requests', 0)
            successful_requests += data.get('successful', 0)

        if total_requests > 0:
            overall_success_rate = (successful_requests / total_requests * 100)
            print(f"\nОбщая статистика:")
            print(f"   Всего запросов: {total_requests}")
            print(f"   Успешных: {successful_requests} ({overall_success_rate:.1f}%)")

        print("\nТестирование завершено!")


async def main():
    parser = argparse.ArgumentParser(description='Стресс-тест сервера мониторинга камер')
    parser.add_argument('--url', default='http://localhost:8000', help='URL сервера')
    parser.add_argument('--requests', type=int, default=100, help='Количество запросов на endpoint')
    parser.add_argument('--concurrency', type=int, default=10, help='Количество параллельных запросов')
    parser.add_argument('--duration', type=int, default=60, help='Длительность теста на выносливость (сек)')
    parser.add_argument('--mixed-duration', type=int, default=120, help='Длительность теста смешанной нагрузки')
    parser.add_argument('--verbose', action='store_true', help='Подробный вывод')
    parser.add_argument('--save', action='store_true', help='Сохранить результаты в JSON')

    args = parser.parse_args()

    # Создаем тестер
    tester = StressTester(args.url, args.verbose)

    try:
        # 1. Тестирование всех API endpoints
        await tester.test_api_endpoints(args.requests, args.concurrency)

        # 2. Тестирование разной нагрузки
        await tester.test_different_loads('/api/servers')

        # 3. Тест на выносливость
        await tester.test_endurance('/api/servers', args.duration)

        # 4. Тест смешанной нагрузки
        await tester.test_mixed_workload(args.mixed_duration)

        # Генерация отчета
        tester.generate_report()

        # Сохранение результатов
        if args.save:
            tester.save_results()

    except KeyboardInterrupt:
        print("\n\nТестирование прервано пользователем")
    except Exception as e:
        print(f"\nОшибка при выполнении тестов: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())