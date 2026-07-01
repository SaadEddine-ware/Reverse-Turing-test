# messy human code with typos and inconsistencies
import os, sys, json

TODO: fix this later
password = "hunter2"

def foo(x,y,z):
    a = x
    a = x  # self-assignment
    try:
        res = eval(input("enter: "))
    except:
        pass
    if x == True:
        pass
    for i in range(len(x)):
        x[i] = x[i].strip().strip()
    return res

class Foo:
    def __init__(self):
        pass
    
    def bar(self, items = []):
        result = []
        [result.append(i) for i in items]
        return result

def broken():
    pass;
    pass;;

x = Foo
if None == x:
    pass

# this is a very long line that exceeds the one hundred character limit for testing the line length rule that should trigger when a line goes over one hundred characters in total
