# EVOLVE-BLOCK-START
def sort_network():
    # Correct adjacent insertion network, 28 comparators.
    return [
        (0, 1),
        (1, 2), (0, 1),
        (2, 3), (1, 2), (0, 1),
        (3, 4), (2, 3), (1, 2), (0, 1),
        (4, 5), (3, 4), (2, 3), (1, 2), (0, 1),
        (5, 6), (4, 5), (3, 4), (2, 3), (1, 2), (0, 1),
        (6, 7), (5, 6), (4, 5), (3, 4), (2, 3), (1, 2), (0, 1),
    ]
# EVOLVE-BLOCK-END
