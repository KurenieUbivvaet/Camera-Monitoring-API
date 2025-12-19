import asyncio
from concurrent.futures import ThreadPoolExecutor
import requests
import urllib3
import warnings



class MacroscopConnector():

    def __init__(self, protocol: str, host: str, port: int = 8080, username: str = "root", password: str = ""):
        self.protocol = protocol
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.base_url = f"{protocol}://{host}:{port}"

    def _get_camera_status_detail(self, camera_id: str):
        """Получает детальную информацию о статусе камеры"""

        try:
            warnings.filterwarnings("ignore")
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            url = f"{self.base_url}/api/channels/{camera_id}/status?login={self.username}&password={self.password}"

            response = requests.get(url, timeout=20, verify=False)

            if response.status_code == 200:
                data = response.json()
                return {
                    "camera_id": camera_id,
                    "receive_video_mbps": data.get("ReceiveVideoMbps", 0),
                    "write_video_mbps": data.get("WriteVideoMbps", 0),
                    "alt_enabled": data.get("AltEnabled", False),
                    "streams_statuses": data.get("StreamsStatuses", []),
                    "status": data.get("Status"),
                    "success": True
                }
            else:
                return {
                    "camera_id": camera_id,
                    "status": f"HTTP {response.status_code}",
                    "success": False
                }

        except Exception as e:
            return {
                "camera_id": camera_id,
                "status": f"Error: {str(e)}",
                "success": False
            }

    async def get_all_cameras_status_async(self):
        """Асинхронная версия получения статусов всех камер"""

        # Сначала получаем список всех камер (синхронно)
        list_url = f"{self.base_url}/api/channels?login={self.username}&password={self.password}"

        try:
            warnings.filterwarnings("ignore")
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            response = requests.get(list_url, timeout=10, verify=False)
            if response.status_code != 200:
                return [{"error": f"Failed to get cameras list: {response.status_code}"}]

            all_cameras = response.json()
            if not isinstance(all_cameras, list):
                return [{"error": "Unexpected response format"}]

            camera_ids = []
            camera_names = {}

            for camera in all_cameras:
                camera_id = camera.get("Id") or camera.get("id") or camera.get("ID")
                camera_name = camera.get("Name") or camera.get("name") or camera.get("NAME")

                if camera_id:
                    camera_ids.append(camera_id)
                    camera_names[camera_id] = camera_name or "Unknown"


            loop = asyncio.get_event_loop()
            with ThreadPoolExecutor(max_workers=10) as executor:
                tasks = [
                    loop.run_in_executor(executor, self._get_camera_status_detail, camera_id)
                    for camera_id in camera_ids
                ]

                # Ждем выполнения всех задач
                results = await asyncio.gather(*tasks, return_exceptions=True)

            # Обрабатываем результаты
            cameras_with_status = []
            for i, result in enumerate(results):
                camera_id = camera_ids[i] if i < len(camera_ids) else "unknown"

                if isinstance(result, Exception):
                    cameras_with_status.append({
                        "camera_id": camera_id,
                        "camera_name": camera_names.get(camera_id, "Unknown"),
                        "status": f"Error: {str(result)}",
                        "error": True
                    })
                elif isinstance(result, dict):
                    if result.get("success"):
                        cameras_with_status.append({
                            "camera_id": camera_id,
                            "camera_name": camera_names.get(camera_id, "Unknown"),
                            "WriteVideoMbps": result["write_video_mbps"],
                            "status": result["status"]
                        })
                    else:
                        cameras_with_status.append({
                            "camera_id": camera_id,
                            "camera_name": camera_names.get(camera_id, "Unknown"),
                            "status": result.get("status", "Error"),
                            "error": True
                        })

            return cameras_with_status

        except Exception as e:
            return [{"error": str(e)}]

