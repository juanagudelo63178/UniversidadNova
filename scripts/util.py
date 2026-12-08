def ensure_env():
    import os
    if not os.getenv('MONGODB_URI'):
        raise RuntimeError('Configure .env local, nunca publique su valor')
