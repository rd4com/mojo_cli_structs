"""Math utilities."""

from std.time import sleep


@fieldwise_init
struct AddNumbers:
    """[App.Command].

    Adds two numbers.
    """

    var A: Int
    """The first number."""
    var B: Int
    """The second number."""

    def Do(self) raises -> String:
        return String(self.A + self.B)


@fieldwise_init
struct Double:
    """[App.Command].

    Gives twice the number.
    """

    var Number: Int
    """The number to double."""

    def Do(self) raises -> String:
        return String(self.Number * 2)


@fieldwise_init
struct Zero:
    """[App.Command].

    Gives zero: a command with no argument.
    """

    def Do(self) raises -> String:
        return "0"


@fieldwise_init
struct CountTo:
    """[App.Command].

    Counts up to a number: a line now, the next a second later.
    """

    var Number: Int
    """Where to stop."""

    def Do[W: Writer](self, mut w: W) raises:
        for i in range(1, self.Number + 1):
            if i > 1:
                sleep(1.0)  # one second, so that each line is seen as it comes
            w.write(i, "\n")
