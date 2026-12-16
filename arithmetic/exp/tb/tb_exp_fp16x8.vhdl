
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_exp_fp16x8 is
end entity;

architecture sim of tb_exp_fp16x8 is

    signal X : std_logic_vector(127 downto 0) := (others => '0');
    signal R : std_logic_vector(127 downto 0);

    type fp16_array is array (0 to 7)
        of std_logic_vector(15 downto 0);

    constant inputs : fp16_array := (
        x"0000", -- 0
        x"3C00", -- 1
        x"BC00", -- -1
        x"4000", -- 2
        x"C000", -- -2
        x"3800", -- 0.5
        x"B800", -- -0.5
        x"4200"  -- 3
    );

    constant expected : fp16_array := (
        x"3C00", -- exp(0)
        x"4170", -- exp(1)
        x"35E3", -- exp(-1)
        x"4764", -- exp(2)
        x"3055", -- exp(-2)
        x"3E98", -- exp(0.5)
        x"38DA", -- exp(-0.5)
        x"4D05"  -- exp(3)
    );

begin

    DUT: entity work.exp_fp16x8
        port map (
            X => X,
            R => R
        );

    process
        variable actual_value   : integer;
        variable expected_value : integer;
    begin
        -- Apply all 8 inputs simultaneously.
        for i in 0 to 7 loop
            X(16*i+15 downto 16*i) <= inputs(i);
        end loop;

        wait for 20 ns;

        -- Check each of the 8 output lanes.
        for i in 0 to 7 loop
            actual_value := to_integer(
                unsigned(R(16*i+15 downto 16*i))
            );

            expected_value := to_integer(
                unsigned(expected(i))
            );

            assert abs(actual_value - expected_value) <= 2
                report "FAIL: EXP lane " &
                       integer'image(i)
                severity error;

            report "PASS: EXP lane " &
                   integer'image(i)
                severity note;
        end loop;

        report "All 8 parallel EXP tests passed!"
            severity note;

        wait;
    end process;

end architecture;
