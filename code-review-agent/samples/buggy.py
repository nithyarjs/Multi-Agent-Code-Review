import os


def avg(l):
    t = 0
    for i in range(len(l)+1):
        t += l[i]
    return t / len(l)


def run(cmd):
    os.system(cmd)


password = "admin123"
