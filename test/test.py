import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles


def pack_inputs(a: int, b: int, m: int, s: int) -> tuple[int, int]:
    """Empaqueta A[3:0], B[3:0] en ui_in y M[2], S[1:0] en uio_in."""
    ui_val = ((b & 0xF) << 4) | (a & 0xF)
    uio_val = ((m & 0x1) << 2) | (s & 0x3)
    return ui_val, uio_val


async def reset_dut(dut):
    """Inicializa senales y aplica reset activo en bajo."""
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 2)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)


@cocotb.test()
async def test_alu_operations(dut):
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())
    await reset_dut(dut)

    # 1. Suma de 4 bits: M=0, S=0 -> uo_out = A + B (4 bits), uio_out[3] = cout
    for a, b in [(3, 4), (10, 5), (15, 1), (15, 15)]:
        ui_val, uio_val = pack_inputs(a, b, m=0, s=0)
        dut.ui_in.value = ui_val
        dut.uio_in.value = uio_val
        await ClockCycles(dut.clk, 1)

        total = a + b
        exp_y = total & 0xF
        exp_cout = 1 if total > 0xF else 0
        got_y = int(dut.uo_out.value)
        got_uio = int(dut.uio_out.value)
        got_cout = (got_uio >> 3) & 0x1

        assert got_y == exp_y, f"Suma A={a}, B={b}: esperado Y={exp_y}, obtenido={got_y}"
        assert got_cout == exp_cout, f"Suma A={a}, B={b}: esperado COUT={exp_cout}, obtenido={got_cout}"

    # 2. Resta de 4 bits: M=0, S=1 -> uo_out = A - B (4 bits), uio_out[4] = bout
    for a, b in [(9, 4), (5, 5), (2, 5), (0, 1)]:
        ui_val, uio_val = pack_inputs(a, b, m=0, s=1)
        dut.ui_in.value = ui_val
        dut.uio_in.value = uio_val
        await ClockCycles(dut.clk, 1)

        exp_bout = 1 if a < b else 0
        exp_y = (a - b) & 0xF
        got_y = int(dut.uo_out.value)
        got_uio = int(dut.uio_out.value)
        got_bout = (got_uio >> 4) & 0x1

        assert got_y == exp_y, f"Resta A={a}, B={b}: esperado Y={exp_y}, obtenido={got_y}"
        assert got_bout == exp_bout, f"Resta A={a}, B={b}: esperado BOUT={exp_bout}, obtenido={got_bout}"

    # 3. Multiplicacion 4x4 bits: M=0, S=2 -> uo_out[7:0] = A * B
    for a, b in [(0, 7), (3, 5), (7, 3), (15, 15)]:
        ui_val, uio_val = pack_inputs(a, b, m=0, s=2)
        dut.ui_in.value = ui_val
        dut.uio_in.value = uio_val
        await ClockCycles(dut.clk, 1)

        exp_y = (a * b) & 0xFF
        got_y = int(dut.uo_out.value)
        assert got_y == exp_y, f"Mult A={a}, B={b}: esperado Y={exp_y}, obtenido={got_y}"

    # 4. Division 2 bits (A[1:0] / B[1:0]): M=0, S=3 -> uo_out[1:0]=q, uo_out[5:4]=r, uio_out[5]=err
    for a2, b2 in [(3, 2), (2, 1), (3, 0), (0, 0)]:
        ui_val, uio_val = pack_inputs(a2, b2, m=0, s=3)
        dut.ui_in.value = ui_val
        dut.uio_in.value = uio_val
        await ClockCycles(dut.clk, 1)

        got_y = int(dut.uo_out.value)
        got_uio = int(dut.uio_out.value)
        got_err = (got_uio >> 5) & 0x1
        exp_err = 1 if b2 == 0 else 0
        assert got_err == exp_err, f"Div A={a2}, B={b2}: esperado ERR={exp_err}, obtenido={got_err}"

        if b2 != 0:
            exp_q = a2 // b2
            exp_r = a2 % b2
            got_q = got_y & 0x3
            got_r = (got_y >> 4) & 0x3
            assert got_q == exp_q, f"Div A={a2}, B={b2}: esperado q={exp_q}, obtenido={got_q}"
            assert got_r == exp_r, f"Div A={a2}, B={b2}: esperado r={exp_r}, obtenido={got_r}"

    # 5. Operaciones logicas de 4 bits: M=1 -> S=0 AND, S=1 OR, S=2 NAND, S=3 NOR
    a_log, b_log = 0b1100, 0b1010
    logic_cases = [
        (0, a_log & b_log),
        (1, a_log | b_log),
        (2, (~(a_log & b_log)) & 0xF),
        (3, (~(a_log | b_log)) & 0xF),
    ]
    for s_sel, exp_y in logic_cases:
        ui_val, uio_val = pack_inputs(a_log, b_log, m=1, s=s_sel)
        dut.ui_in.value = ui_val
        dut.uio_in.value = uio_val
        await ClockCycles(dut.clk, 1)

        got_y = int(dut.uo_out.value)
        assert got_y == exp_y, f"Logica M=1, S={s_sel}: esperado Y={exp_y:#x}, obtenido={got_y:#x}"

    # Verifica habilitacion de pines bidireccionales de salida (bits [5:3] en 1)
    assert (int(dut.uio_oe.value) & 0b0011_1000) == 0b0011_1000
