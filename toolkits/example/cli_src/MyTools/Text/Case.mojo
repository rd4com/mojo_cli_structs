"""Case: upper and lower letters."""


@fieldwise_init
struct Upper:
    """[App.Command].

    Gives the word in upper letters.
    """

    var Word: String
    """The word to change."""

    def Do(self) raises -> String:
        return self.Word.upper()
