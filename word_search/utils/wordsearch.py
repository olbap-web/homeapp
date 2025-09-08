import random

def _dirs(allow_diagonal: bool):
    base = [(0,1),(1,0),(0,-1),(-1,0)]
    diags = [(1,1),(1,-1),(-1,1),(-1,-1)]
    return base + diags if allow_diagonal else base

def generate_puzzle(size:int, words:list, allow_diagonal=True, allow_reverse=True, alphabet="ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"):
    grid = [['' for _ in range(size)] for _ in range(size)]
    placements = {}
    words = [w.strip().upper().replace(" ","") for w in words if w.strip()]
    words.sort(key=len, reverse=True)

    for w in words:
        placed = False
        tries = 600
        while tries > 0 and not placed:
            tries -= 1
            r = random.randrange(size)
            c = random.randrange(size)
            dr, dc = random.choice(_dirs(allow_diagonal))
            w2 = w[::-1] if (allow_reverse and random.random()<0.5) else w
            rr, cc = r, c
            ok = True
            for ch in w2:
                if not (0 <= rr < size and 0 <= cc < size):
                    ok = False; break
                existing = grid[rr][cc]
                if existing not in ('', ch):
                    ok = False; break
                rr += dr; cc += dc
            if not ok:
                continue
            rr, cc = r, c
            path = []
            for ch in w2:
                grid[rr][cc] = ch
                path.append([rr,cc])
                rr += dr; cc += dc
            placements[w] = path
            placed = True
        if not placed:
            raise RuntimeError(f"No se pudo colocar {w} en {size}x{size}")

    for i in range(size):
        for j in range(size):
            if grid[i][j] == '':
                grid[i][j] = random.choice(alphabet)

    grid_str = [''.join(row) for row in grid]
    return grid_str, placements

def path_is_straight_and_contiguous(path):
    if len(path) < 2:
        return True
    dr = path[1][0] - path[0][0]
    dc = path[1][1] - path[0][1]
    dr = 0 if dr==0 else (1 if dr>0 else -1)
    dc = 0 if dc==0 else (1 if dc>0 else -1)
    if dr==0 and dc==0:
        return False
    r,c = path[0]
    for i in range(1,len(path)):
        r += dr; c += dc
        if [r,c] != path[i]:
            return False
    return True

def read_word_from_grid(grid_rows, path):
    chars = []
    for r,c in path:
        if not (0 <= r < len(grid_rows) and 0 <= c < len(grid_rows[0])):
            return None
        chars.append(grid_rows[r][c])
    return ''.join(chars)
