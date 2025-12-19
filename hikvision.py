from hikvisionapi import AsyncClient
from typing import Dict, Any

class ExtendedHikvisionClient(AsyncClient):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    async def _ping_device(self):
        try:
            await self.system.deviceInfo(timeout=5)
            return True
        except:
            return False

    async def get_system_health(self) -> Dict[str, Any]:
        result = {}

        try:
            result['ping'] = await self._ping_device()

            pref = await self.system.perfomance()
            result['cpu'] = pref.get('cpuUsage', 'N/A')
            result['memory'] = pref.get('memoryUsage', 'N/A')
            return result

        except Exception as e:
            result['error'] = str(e)
            return result