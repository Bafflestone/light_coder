# example.py
class Greeter:
    def __init__(self, name):
        self.name = name

    def greet(self):
        print(f"Hello, {self.name}!")

def main():
    g = Greeter("Alice")
    g.greet()
