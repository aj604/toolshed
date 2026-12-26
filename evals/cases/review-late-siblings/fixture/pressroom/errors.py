class PrinterError(Exception):
    """The printer refused or dropped the job: off, out of paper, jammed, unreachable."""


class BadFile(Exception):
    """The file itself can't be printed: damaged, locked, or not a format we take."""
