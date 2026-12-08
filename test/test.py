import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


def pack_ab(a: int, b: int) -> int:
    return ((b & 0xF) << 4) | (a & 0xF)


def pack_ctrl(m: int, s: int) -> int:
    return ((m & 0x1) << 2) | (s & 0x3)


def read_int(signal) -> int:
    val = signal.value
    try:
        return int(val)
    except ValueError:
        # Si hay bits x/z, muestra el valor binario en el log para diagnosticar
        raise AssertionError(f"La señal {signal._path} tiene bits indefinidos (x/z): {val.binstr}")


@cocotb.test()
async def test_project(dut):
    dut._log.info("Probando tt_um_alu_top")

    # Reloj y reset limpio
    clock = Clock(dut.clk, 20, units="ns")
    cocotb.start_soon(clock.start())

    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    await Timer(20, units="ns")

    dut.rst_n.value = 1
    await Timer(20, units="ns")

    # 1. Suma: 5 + 3 = 8 (M=0, S=0)
    dut.ui_in.value = pack_ab(5, 3)
    dut.uio_in.value = pack_ctrl(m=0, s=0)
    await Timer(10, units="ns")
    uo = read_int(dut.uo_out)
    assert uo == 8, f"Suma esperada 8, obtuvo {uo}"

    # 2. Resta: 9 - 4 = 5 (M=0, S=1)
    dut.ui_in.value = pack_ab(9, 4)
    dut.uio_in.value = pack_ctrl(m=0, s=1)
    await Timer(10, units="ns")
    uo = read_int(dut.uo_out)
    assert uo == 5, f"Resta esperada 5, obtuvo {uo}"

    # 3. Multiplicacion: 6 * 7 = 42 (M=0, S=2)
    dut.ui_in.value = pack_ab(6, 7)
    dut.uio_in.value = pack_ctrl(m=0, s=2)
    await Timer(10, units="ns")
    uo = read_int(dut.uo_out)
    assert uo == 42, f"Multiplicacion esperada 42, obtuvo {uo}"

    # 4. Division de 2 bits: A[1:0]=3 (7 & 3), B[1:0]=2 (6 & 3) -> q=1, r=1
    # bus_div = {2'b00, r, 2'b00, q} = 8'b00_01_00_01 = 0x11 (17)
    dut.ui_in.value = pack_ab(7, 6)
    dut.uio_in.value = pack_ctrl(m=0, s=3)
    await Timer(10, units="ns")
    uo = read_int(dut.uo_out)
    assert uo == 0x11, f"Division esperada 0x11 (17), obtuvo {hex(uo)} ({uo})"

    # 5. AND: 0b1100 & 0b1010 = 0b1000 (M=1, S=0)
    dut.ui_in.value = pack_ab(0b1100, 0b1010)
    dut.uio_in.value = pack_ctrl(m=1, s=0)
    await Timer(10, units="ns")
    uo = read_int(dut.uo_out)
    assert uo == 0b1000, f"AND esperado 8, obtuvo {uo}"

    # 6. OR: 0b1100 | 0b1010 = 0b1110 (M=1, S=1)
    dut.ui_in.value = pack_ab(0b1100, 0b1010)
    dut.uio_in.value = pack_ctrl(m=1, s=1)
    await Timer(10, units="ns")
    uo = read_int(dut.uo_out)
    assert uo == 0b1110, f"OR esperado 14, obtuvo {uo}"
