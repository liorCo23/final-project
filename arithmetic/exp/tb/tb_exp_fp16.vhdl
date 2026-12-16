
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity tb_exp_fp16 is
end entity;

architecture sim of tb_exp_fp16 is
    signal X : std_logic_vector(15 downto 0);
    signal R : std_logic_vector(15 downto 0);
begin

    DUT: entity work.IEEEFPExp_5_10_comb_uid2
        port map (
            X => X,
            R => R
        );

    process
        procedure check_exp(
            constant input_bits    : in std_logic_vector(15 downto 0);
            constant expected_bits : in std_logic_vector(15 downto 0);
            constant test_name     : in string
        ) is
            variable actual   : integer;
            variable expected : integer;
        begin
            X <= input_bits;
            wait for 20 ns;

            actual := to_integer(unsigned(R));
            expected := to_integer(unsigned(expected_bits));

            assert abs(actual - expected) <= 2
                report "FAIL: " & test_name &
                       " expected=" & integer'image(expected) &
                       " actual=" & integer'image(actual)
                severity error;

            report "PASS: " & test_name severity note;
        end procedure;
    begin

        check_exp(x"0000", x"3C00", "exp(0)");
        check_exp(x"3C00", x"4170", "exp(1)");
        check_exp(x"BC00", x"35E3", "exp(-1)");

        check_exp(x"4000", x"4764", "exp(2)");
        check_exp(x"C000", x"3055", "exp(-2)");

        check_exp(x"3800", x"3E98", "exp(0.5)");
        check_exp(x"B800", x"38DA", "exp(-0.5)");

        report "All extended EXP tests completed!"
            severity note;

        wait;
    end process;

end architecture;
