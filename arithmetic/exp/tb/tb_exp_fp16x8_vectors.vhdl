library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity tb_exp_fp16x8_vectors is
end entity;

architecture sim of tb_exp_fp16x8_vectors is
    subtype half is std_logic_vector(15 downto 0);
    type lanes is array (0 to 7) of half;
    signal x, r : std_logic_vector(127 downto 0) := (others => '0');

    function matches(a, e : half) return boolean is
    begin
        if is_x(a) then
            return false;
        elsif e = x"7E00" then
            return a(14 downto 9) = "111111"; -- quiet NaN, any sign/payload
        elsif e = x"7C00" then
            return a = x"7C00";
        elsif a(14 downto 10) = "11111" then
            return false;
        end if;
        return a = e;
    end function;
begin
    dut : entity work.exp_fp16x8 port map (X => x, R => r);

    process
        file vectors : text open read_mode is "vectors.txt";
        file results : text open write_mode is "actual.txt";
        variable row, outputs : line;
        variable stimulus, expected : lanes;
        variable a : half;
        variable count, failures : natural := 0;
    begin
        while not endfile(vectors) loop
            readline(vectors, row);
            for i in lanes'range loop
                hread(row, stimulus(i));
                hread(row, expected(i));
                x(16*i+15 downto 16*i) <= stimulus(i);
            end loop;
            wait for 20 ns;
            count := count + 1;
            for i in lanes'range loop
                a := r(16*i+15 downto 16*i);
                write(outputs, string'(" "));
                hwrite(outputs, a);
                if not matches(a, expected(i)) then
                    failures := failures + 1;
                    if failures <= 8 then
                        report "vector " & natural'image(count) & " lane " &
                            integer'image(i) & " X=" & to_hstring(stimulus(i)) &
                            " expected=" & to_hstring(expected(i)) &
                            " actual=" & to_hstring(a) severity warning;
                    end if;
                end if;
            end loop;
            writeline(results, outputs);
        end loop;
        file_close(results);
        report "vectors=" & natural'image(count) &
            " strict failures=" & natural'image(failures);
        assert count >= 2048 and failures = 0
            report "EXPx8 strict verification failed" severity failure;
        wait;
    end process;
end architecture;
