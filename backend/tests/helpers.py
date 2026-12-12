import hashlib
import threading

from sqlalchemy.orm import sessionmaker

from app.models import User


def add_user(session, email, balance=0):
    u = User(email=email, password_hash="x", api_key=hashlib.md5(email.encode()).hexdigest(), balance=balance)
    session.add(u)
    session.commit()
    return u.id


def fresh(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)()


def run_threads(engine, jobs):
    """Chạy các job (hàm nhận session) đồng thời; trả về danh sách kết quả: chuỗi job trả về (nếu có) hoặc 'ok', hoặc tên lỗi."""
    barrier, results = threading.Barrier(len(jobs)), []

    def worker(job):
        s = fresh(engine)
        try:
            barrier.wait()
            out = job(s)
            results.append(out if isinstance(out, str) else "ok")
        except Exception as e:  # noqa: BLE001
            results.append(type(e).__name__)
        finally:
            s.close()

    threads = [threading.Thread(target=worker, args=(j,)) for j in jobs]
    [t.start() for t in threads]
    [t.join() for t in threads]
    return results
