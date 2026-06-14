# Pure EL Retry Module
# Retry failed operations with backoff without Python FFI

def retry(fn, max_attempts=3, delay=0.1, backoff=2.0):
    last_error = null
    attempt = 0
    while attempt < int(max_attempts):
        try:
            return fn()
        except e:
            last_error = e
            attempt = attempt + 1
            if attempt >= int(max_attempts):
                raise last_error
            sleep(delay)
            delay = float(delay) * float(backoff)
    return null

def retry_with_backoff(fn, max_attempts=3, initial_delay=0.1):
    return retry(fn, max_attempts, initial_delay, 2.0)

def retry_fixed_delay(fn, max_attempts=3, delay=0.5):
    return retry(fn, max_attempts, delay, 1.0)

def retry_if_error(fn, max_attempts=3):
    return retry(fn, max_attempts, 0.1, 2.0)
