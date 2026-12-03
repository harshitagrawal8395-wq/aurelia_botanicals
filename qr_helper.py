GF_EXP = [0] * 512
GF_LOG = [0] * 256

def _init_gf():
    x = 1
    for i in range(255):
        GF_EXP[i] = x
        GF_LOG[x] = i
        x <<= 1
        if x & 0x100:
            x ^= 0x11D
    for i in range(255, 512):
        GF_EXP[i] = GF_EXP[i - 255]

_init_gf()

def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return GF_EXP[(GF_LOG[a] + GF_LOG[b]) % 255]

def _rs_generator_poly(nsym):
    g = [1]
    for i in range(nsym):
        ng = [0] * (len(g) + 1)
        for j, coef in enumerate(g):
            ng[j] ^= coef
            ng[j + 1] ^= _gf_mul(coef, GF_EXP[i])
        g = ng
    return g

def _rs_encode_msg(msg_in, nsym):
    gen = _rs_generator_poly(nsym)
    res = [0] * (len(msg_in) + nsym)
    for i, b in enumerate(msg_in):
        res[i] = b
    for i in range(len(msg_in)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return msg_in + res[len(msg_in):]

VERSION_SPECS = [
    (1, 21, 19, 7),
    (2, 25, 34, 10),
    (3, 29, 55, 15),
    (4, 33, 80, 20),
    (5, 37, 108, 26),
]

def generate_qr_svg(data: str, box_size: int = 8, border: int = 3) -> str:
    raw = data.encode("utf-8")
    bit_stream = []

    def push_bits(val, length):
        for b in range(length - 1, -1, -1):
            bit_stream.append((val >> b) & 1)

    push_bits(0b0100, 4)
    push_bits(len(raw), 8)
    for byte in raw:
        push_bits(byte, 8)

    chosen = VERSION_SPECS[-1]
    for ver, size, data_cap, ec_cap in VERSION_SPECS:
        if len(bit_stream) <= data_cap * 8:
            chosen = (ver, size, data_cap, ec_cap)
            break

    ver, size, data_cap, ec_cap = chosen
    max_bits = data_cap * 8
    bit_stream = bit_stream[:max_bits]

    term_len = min(4, max_bits - len(bit_stream))
    push_bits(0, term_len)

    while len(bit_stream) % 8 != 0 and len(bit_stream) < max_bits:
        bit_stream.append(0)

    codewords = []
    for i in range(0, len(bit_stream), 8):
        val = 0
        for j in range(8):
            val = (val << 1) | bit_stream[i + j]
        codewords.append(val)

    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(codewords) < data_cap:
        codewords.append(pad_bytes[idx % 2])
        idx += 1

    full_stream = _rs_encode_msg(codewords, ec_cap)
    bits = []
    for cw in full_stream:
        for b in range(7, -1, -1):
            bits.append((cw >> b) & 1)

    matrix = [[None for _ in range(size)] for _ in range(size)]
    is_func = [[False for _ in range(size)] for _ in range(size)]

    def place_finder(r0, c0):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < size and 0 <= cc < size:
                    dark = (0 <= r <= 6 and (c in (0, 6))) or (0 <= c <= 6 and (r in (0, 6))) or (2 <= r <= 4 and 2 <= c <= 4)
                    matrix[rr][cc] = 1 if dark else 0
                    is_func[rr][cc] = True

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    if ver >= 2:
        ar, ac = size - 9, size - 9
        for r in range(-2, 3):
            for c in range(-2, 3):
                dark = (abs(r) == 2 or abs(c) == 2 or (r == 0 and c == 0))
                matrix[ar + r][ac + c] = 1 if dark else 0
                is_func[ar + r][ac + c] = True

    for i in range(8, size - 8):
        val = 1 if i % 2 == 0 else 0
        if not is_func[6][i]:
            matrix[6][i] = val
            is_func[6][i] = True
        if not is_func[i][6]:
            matrix[i][6] = val
            is_func[i][6] = True

    matrix[size - 8][8] = 1
    is_func[size - 8][8] = True

    fmt_bits = [int(ch) for ch in "111011111000100"]
    for i in range(6):
        is_func[8][i] = True
        is_func[i][8] = True
    is_func[8][7] = True
    is_func[8][8] = True
    is_func[7][8] = True
    for i in range(8):
        is_func[8][size - 1 - i] = True
    for i in range(7):
        is_func[size - 1 - i][8] = True

    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if c >= 0 and not is_func[r][c]:
                    b = bits[bit_idx] if bit_idx < len(bits) else 0
                    bit_idx += 1
                    if (r + c) % 2 == 0:
                        b ^= 1
                    matrix[r][c] = b
        col -= 2
        upward = not upward

    tl_coords = [(8,0),(8,1),(8,2),(8,3),(8,4),(8,5),(8,7),(8,8),(7,8),(5,8),(4,8),(3,8),(2,8),(1,8),(0,8)]
    for idx_f, (rr, cc) in enumerate(tl_coords):
        matrix[rr][cc] = fmt_bits[idx_f]
    for idx_f in range(8):
        matrix[8][size - 1 - idx_f] = fmt_bits[idx_f]
    for idx_f in range(8, 15):
        matrix[size - 15 + idx_f][8] = fmt_bits[idx_f]

    total_cells = size + border * 2
    px_size = total_cells * box_size
    rects = []
    for r in range(size):
        for c in range(size):
            if matrix[r][c] == 1:
                x = (c + border) * box_size
                y = (r + border) * box_size
                rects.append(f'<rect x="{x}" y="{y}" width="{box_size}" height="{box_size}" fill="#111827"/>')

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {px_size} {px_size}" width="176" height="176">'
        f'<rect width="{px_size}" height="{px_size}" fill="#ffffff"/>'
        + "".join(rects)
        + '</svg>'
    )
