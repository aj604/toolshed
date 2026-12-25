class Stock:
    def __init__(self, shelf):
        self.shelf = dict(shelf)

    def on_shelf(self, item):
        return self.shelf.get(item, 0)
