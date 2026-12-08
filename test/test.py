
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles


def build_bus_values(op_a: int, op_b: int, mode: int, sel: int) -> tuple[int, int]:
    """Combina A[3:0] y B[3:0] para ui_in, y M[2] con S[1:0] para uio_in."""
    ui_bus = ((op_b & 0x0F) << 4) | (op_a & 0x0F)
    uio_bus = ((mode & 0x01) << 2) | (sel & 0x03)
    return ui_bus, uio_bus


async def apply_reset(dut):
    """Deja las entradas en cero y libera rst_n tras varios ciclos de reloj."""
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 1)


async def drive_and_step(dut, op_a: int, op_b: int, mode: int, sel: int):
    """Aplica un vector de prueba y espera un ciclo de reloj."""
    ui_bus, uio_bus = build_bus_values(op_a, op_b, mode, sel)
    dut.ui_in.value = ui_bus
    dut.uio_in.value = uio_bus
    await ClockCycles(dut.clk, 1)


@cocotb.test()
async def test_project(dut):
    dut._log.info("Iniciando pruebas de tt_um_alu_top")

    clk_gen = Clock(dut.clk, 10, unit="us")
    cocotb.start_soon(clk_gen.start())
    await apply_reset(dut)

    # Caso directo con A = 3 (0011) y B = 5 (0101) -> ui_in = 0x53
    a_fix, b_fix = 3, 5
    direct_checks = [
        (0, 0, 8, None),                     # Suma: 3 + 5 = 8
        (0, 1, 14, 1),                       # Resta: 3 - 5 = 14 (4 bits), BOUT = 1
        (0, 2, 15, None),                    # Multiplicacion: 3 * 5 = 15
        (0, 3, 3, None),                     # Division 2-bit: 3 / 1 -> cociente 3
        (1, 0, a_fix & b_fix, None),         # AND: 1
        (1, 1, a_fix | b_fix, None),         # OR: 7
        (1, 2, (~(a_fix & b_fix)) & 0x0F, None),  # NAND: 14
        (1, 3, (~(a_fix | b_fix)) & 0x0F, None),  # NOR: 8
    ]

    for mode_val, sel_val, expected_low, expected_bout in direct_checks:
        await drive_and_step(dut, a_fix, b_fix, mode_val, sel_val)
        out_val = int(dut.uo_out.value)
        uio_val = int(dut.uio_out.value)

        if mode_val == 0 and sel_val == 3:
            assert (out_val & 0x03) == expected_low, (
                f"Cociente incorrecto en modo={mode_val}, sel={sel_val}: {out_val:#x}"
            )
        elif mode_val == 0 and sel_val in (0, 2):
            assert out_val == expected_low, (
                f"Salida incorrecta en modo={mode_val}, sel={sel_val}: {out_val}"
            )
        else:
            assert (out_val & 0x0F) == expected_low, (
                f"Salida de 4 bits incorrecta en modo={mode_val}, sel={sel_val}: {out_val:#x}"
            )

        if expected_bout is not None:
            bout_bit = (uio_val >> 4) & 0x01
            assert bout_bit == expected_bout, (
                f"BOUT incorrecto: esperado {expected_bout}, obtenido {bout_bit}"
            )

# Barrido adicional de sumas y acarreo (COUT en uio_out[3])
    for op_a, op_b in [(0, 0), (7, 8), (15, 1), (15, 15)]:
        await drive_and_step(dut, op_a, op_b, mode=0, sel=0)
        raw_sum = op_a + op_b
        assert (int(dut.uo_out.value) & 0x0F) == (raw_sum & 0x0F)
        assert ((int(dut.uio_out.value) >> 3) & 0x01) == (1 if raw_sum > 0x0F else 0)

    # Barrido adicional de restas y prestamo (BOUT en uio_out[4])
    for op_a, op_b in [(12, 5), (6, 6), (1, 4), (0, 15)]:
        await drive_and_step(dut, op_a, op_b, mode=0, sel=1)
        assert (int(dut.uo_out.value) & 0x0F) == ((op_a - op_b) & 0x0F)
        assert ((int(dut.uio_out.value) >> 4) & 0x01) == (1 if op_a < op_b else 0)

    # Barrido adicional de multiplicacion 4x4 en 8 bits
    for op_a, op_b in [(0, 9), (4, 4), (12, 3), (15, 15)]:
        await drive_and_step(dut, op_a, op_b, mode=0, sel=2)
        assert int(dut.uo_out.value) == ((op_a * op_b) & 0xFF)

    # Casos de division de 2 bits incluyendo divisor en cero (ERR en uio_out[5])
    for op_a, op_b in [(3, 2), (2, 1), (1, 0), (0, 0)]:
        await drive_and_step(dut, op_a & 0x03, op_b & 0x03, mode=0, sel=3)
        out_val = int(dut.uo_out.value)
        err_bit = (int(dut.uio_out.value) >> 5) & 0x01
        if (op_b & 0x03) == 0:
            assert err_bit == 1
        else:
            assert err_bit == 0
            assert (out_val & 0x03) == ((op_a & 0x03) // (op_b & 0x03))
            assert ((out_val >> 4) & 0x03) == ((op_a & 0x03) % (op_b & 0x03))

    # Barrido logico con distintos vectores de entrada
    for op_a, op_b in [(0b1100, 0b1010), (0b0101, 0b0011)]:
        logic_table = [
            (0, op_a & op_b),
            (1, op_a | op_b),
            (2, (~(op_a & op_b)) & 0x0F),
            (3, (~(op_a | op_b)) & 0x0F),
        ]
        for sel_val, exp_res in logic_table:
            await drive_and_step(dut, op_a, op_b, mode=1, sel=sel_val)
            assert (int(dut.uo_out.value) & 0x0F) == exp_res

    # Verificacion de habilitacion de pines de salida en uio_oe[5:3]
    assert (int(dut.uio_oe.value) & 0b0011_1000) == 0b0011_1000
    dut._log.info("Pruebas de tt_um_alu_top completadas")
