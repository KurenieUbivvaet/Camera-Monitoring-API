import json
from urllib.parse import urlencode
import urllib3
import ssl


class TrassirCameraControl:
    def __init__(self, host: str, port: str, username: str, password: str):
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS)
        ssl_context.verify_mode = ssl.CERT_NONE
        ssl_context.check_hostname = False
        ssl_context.set_ciphers('DEFAULT@SECLEVEL=1')

        self.params = {"username": username, "password": password}
        self.base_url = f'https://{host}:{port}'
        self.http = urllib3.PoolManager(
            ssl_context=ssl_context,
            timeout=urllib3.Timeout(connect=10.0, read=20.0)
        )

    def get_connection_sid(self):
        get_sid_url = f'{self.base_url}/login?{urlencode(self.params)}'
        try:
            response = self.http.request("GET", get_sid_url)
            data = response.json()
            if data["success"] == 1:
                sid = data["sid"]
                return sid
            else:
                return None

        except Exception as e:
            print(f"Ошибка: {type(e).__name__}: {e}")
            return print(f"Ошибка при получении сида: {type(e).__name__}: {e}"), None

    def get_health(self):
        conn = self.get_connection_sid()
        if conn:
            params = {"sid": conn}
            url = f'{self.base_url}/health?{urlencode(params)}'
            try:
                response = self.http.request("GET", url)
                json_end = response.data.decode('utf-8')
                json_data = json.loads(extract_json_from_text(json_end, '{', '}'))
                return json_data

            except Exception as e:
                return print(f"Ошибка при получении объектов:{url} {type(e).__name__}: {e}"), None
        else:
            return None

    def get_objects_list(self, sid: str):
        params = {"password": sid}
        url = f"{self.base_url}/objects/?{urlencode(params)}"
        try:
            response = self.http.request("GET", url)
            json_end = response.data.decode('utf-8')
            json_data = json.loads(extract_json_from_text(json_end,'[', ']'))
            return json_data

        except Exception as e:
            return print(f"Ошибка при получении объектов:{url} {type(e).__name__}: {e}"), None


def extract_json_from_text(text, start_point: str, end_point: str):
    start = text.find(start_point)
    if start == -1:
        return None

    stack = []
    end = -1

    for i in range(start, len(text)):
        if text[i] == start_point:
            stack.append(start_point)
        elif text[i] == end_point:
            stack.pop()
            if not stack:
                end = i + 1
                break

    if end == -1:
        return None

    return text[start:end]

def main():
    with open('./config/tras_conf.json', 'r', encoding='utf-8') as f:
        SERVERS = json.load(f)

    conn = TrassirCameraControl(
        host=SERVERS["server_ip"],
        port=SERVERS["port"],
        username=SERVERS["login"],
        password=SERVERS["password"]
    )
    data = conn.get_health()
    return data

if __name__ == "__main__":
    result = main()
    print("Успешно получены данные:")
    print(json.dumps(result, indent=2, ensure_ascii=False))