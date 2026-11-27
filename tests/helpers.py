"""Helpers that build lines in the fixed-width file formats.

These are written out by hand (not by calling the Back End's own format
functions) so that a bug in the Back End can't hide itself by being used on
both sides of a test.

Layouts (spaces shown as _):
    accounts    UUUUUUUUUUUUUUU_TT_CCCCCCCCC                  username(15) type(2) credit(9)
    games       NNNNNNNNNNNNNNNNNNNNNNNNN_SSSSSSSSSSSSSSS_PPPPPP   name(25) seller(15) price(6)
    collection  NNNNNNNNNNNNNNNNNNNNNNNNN_OOOOOOOOOOOOOOO      game(25) owner(15)
"""

ACCOUNT_END = "END".ljust(28)
GAME_END = "END".ljust(42) + "000000"
COLLECTION_END = "END".ljust(41)


def account_line(name, user_type, credit):
    return f"{name:<15} {user_type} {credit:09.2f}"


def game_line(name, seller, price):
    return f"{name:<25} {seller:<15} {price:06.2f}"


def collection_line(game, owner):
    return f"{game:<25} {owner:<15}"


# Daily Transaction File records. Every record starts with a 2 digit code and a space.
def account_record(code, name, user_type, credit):
    """Codes 00, 01, 02 and 06."""
    return f"{code} {name:<15} {user_type} {credit:09.2f}"


def sell_record(game, seller, price):
    return f"03 {game:<25} {seller:<15} {price:06.2f}"


def buy_record(game, seller, buyer, price):
    return f"04 {game:<25} {seller:<15} {buyer:<15} {price:06.2f}"


def refund_record(buyer, seller, amount):
    return f"05 {buyer:<15} {seller:<15} {amount:09.2f}"


def write_file(path, lines):
    """Write lines to path (a pathlib.Path) and return the path as a string."""
    path.write_text("".join(line + "\n" for line in lines))
    return str(path)
