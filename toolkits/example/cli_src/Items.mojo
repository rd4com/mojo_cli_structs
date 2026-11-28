"""Items: one command with every kind of argument."""


@fieldwise_init
struct GetItems:
    """[App.Command].

    Shows the arguments it was given.
    One field per kind of type the framework knows.
    """

    var Number: Int
    """How many items."""
    var Ratio: Float64
    """A number with a dot."""
    var Name: String
    """The name of the bag."""
    var SomeBool: Bool
    """True or False."""
    var SomeList: List[Int]
    """Any count of numbers: give it once per number."""
    var SomeMaybeInt: Optional[Int]
    """A number, or nothing."""
    var Names: List[String]
    """Any count of texts: give it once per text."""

    def Do(self) raises -> String:
        if self.Number < 0:
            raise Error("Number must not be negative")
        var text = "Number: " + String(self.Number)
        text += "\nRatio: " + String(self.Ratio)
        text += "\nName: " + self.Name
        text += "\nSomeBool: " + String(self.SomeBool)
        text += "\nSomeList: " + String(self.SomeList)
        text += "\nSomeMaybeInt: " + String(self.SomeMaybeInt)
        text += "\nNames: " + String(len(self.Names))
        for name in self.Names:
            text += "\n  <" + name + ">"
        return text


struct NotACommand:
    """A plain struct: the framework leaves it alone.
    """

    var x: Int
