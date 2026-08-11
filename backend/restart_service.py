"""Daphne 服务自重启脚本（由 BackupRestoreView 在恢复数据库后调用）。"""
import argparse
import subprocess
import sys
import time


def restart(old_pid: int, host: str, port: int):
    # 等待当前 HTTP 响应返回给客户端
    time.sleep(2)

    # 结束旧进程
    try:
        subprocess.run(['taskkill', '/PID', str(old_pid), '/F'], capture_output=True)
    except Exception as e:
        print(f'结束旧进程失败: {e}', file=sys.stderr)

    # 等待端口释放
    for _ in range(10):
        time.sleep(0.5)
        check = subprocess.run(
            ['netstat', '-ano', '|', 'findstr', f':{port}'],
            capture_output=True, text=True, shell=True
        )
        if str(old_pid) not in check.stdout:
            break

    # 启动新 Daphne 进程
    subprocess.Popen(
        [sys.executable, '-m', 'daphne', '-b', host, '-p', str(port), 'config.asgi:application'],
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    restart(args.pid, args.host, args.port)
