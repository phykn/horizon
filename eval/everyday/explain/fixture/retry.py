import random
import time


def fetch(call, tries=5, base=0.5, cap=8):
    for n in range(tries):
        try:
            return call()
        except TimeoutError:
            if n == tries - 1:
                raise
            time.sleep(random.uniform(0, min(cap, base * 2 ** n)))
