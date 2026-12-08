import cocotb
from cocotb.triggers import Timer


def pack_ab(a: int, b: int) -> int:
    return ((b & 0xF) << 4) | (a & 0xF)


def pack_ctrl(m: int, s: int) -> int:
    return ((m & 0x1) << 2) | (s & 0x3)


@cocotb.test()
async def test_project(dut):
    dut._log.info("Probando tt_um_alu_top")

    dut.ena.value = 1
    dut.clk.value = 0
    dut.rst_n.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    await Timer(10, units="ns")

    # Suma: 5 + 3 = 8
    dut.ui_in.value = pack_ab(5, 3)
    dut.uio_in.value = pack_ctrl(m=0, s=0)
    await Timer(10, units="ns")
    assert int(dut.uo_out.value) == 8

    # Resta: 9 - 4 = 5
    dut.ui_in.value = pack_ab(9, 4)
    dut.uio_in.value = pack_ctrl(m=0, s=1)
    await Timer(10, units="ns")
    assert int(dut.uo_out.value) == 5

    # Multiplicacion: 6 * 7 = 42
    dut.ui_in.value = pack_ab(6, 7)
    dut.uio_in.value = pack_ctrl(m=0, s=2)
    await Timer(10, units="ns")
    assert int(dut.uo_out.value) == 42

    # Division de 2 bits: A[1:0]=3, B[1:0]=2 -> q=1, r=1 -> 0x41
    dut.ui_in.value = pack_ab(7, 6)
    dut.uio_in.value = pack_ctrl(m=0, s=3)
    await Timer(10, units="ns")
    assert int(dut.uo_out.value) == 0x41

    # AND: 0b1100 & 0b1010 = 0b1000
    dut.ui_in.value = pack_ab(0b1100, 0b1010)
    dut.uio_in.value = pack_ctrl(m=1, s=0)
    await Timer(10, units="ns")
    assert int(dut.uo_out.value) == 0b1000

    # OR: 0b1100 | 0b1010 = 0b1110
    dut.uio_in.value = pack_ctrl(m=1, s=1)
    await Timer(10, units="ns")
    assert int(dut.uo_out.value) == 0b1110
