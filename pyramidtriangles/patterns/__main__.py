from .workshop import main

# The code is in a module of its own, because the processes that it starts can't import this file.
if __name__ == '__main__':
    main()
