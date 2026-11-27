workers = 1
threads = 4


def post_fork(server, worker):
    from app import start_poll_thread
    start_poll_thread()
