import multiprocessing

workers = multiprocessing.cpu_count() * 2 + 1
worker_class = 'sync'
threads = 2
worker_connections = 1000
timeout = 30
graceful_timeout = 30
max_requests = 5000
max_requests_jitter = 500
bind = '0.0.0.0:8000'
