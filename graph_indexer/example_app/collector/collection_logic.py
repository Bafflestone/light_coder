# example.py
class Collector:
    def __init__(self, name):
        self.name = name

    def collect(self):
        print(f"Hello, {self.name}!")

def go_collect():
    pass

def main():
    c = Collector("Alice")
    c.collect()
