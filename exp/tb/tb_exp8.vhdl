library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

-- Self-checking smoke/regression TB for the combinational eight-lane wrapper.
-- Finite expected values are independently rounded binary16 references.
-- Allow <= 1 ULP for FloPoCo's faithfully rounded exponential.
entity tb_exp8 is
end entity;

architecture sim of tb_exp8 is
  signal X : std_logic_vector(127 downto 0) := (others => '0');
  signal R : std_logic_vector(127 downto 0);

  type half_array is array (0 to 7) of std_logic_vector(15 downto 0);

  function pack(v : half_array) return std_logic_vector is
    variable result : std_logic_vector(127 downto 0);
  begin
    for i in 0 to 7 loop
      result(16*i+15 downto 16*i) := v(i);
    end loop;
    return result;
  end function;

  procedure check_vector(
    signal xin : out std_logic_vector(127 downto 0);
    signal rout : in std_logic_vector(127 downto 0);
    constant inputs : half_array;
    constant expected : half_array;
    constant label_text : string
  ) is
    variable got : unsigned(15 downto 0);
    variable want : unsigned(15 downto 0);
    variable distance : integer;
  begin
    xin <= pack(inputs);
    wait for 10 ns;
    for i in 0 to 7 loop
      got := unsigned(rout(16*i+15 downto 16*i));
      want := unsigned(expected(i));
      if expected(i) = x"7C00" or expected(i) = x"0000" or expected(i) = x"3C00" then
        assert std_logic_vector(got) = expected(i)
          report label_text & ": lane " & integer'image(i) & " special/zero case mismatch"
          severity error;
      else
        distance := abs(to_integer(got) - to_integer(want));
        assert distance <= 1
          report label_text & ": lane " & integer'image(i) &
                 " expected within 1 ULP, observed distance=" & integer'image(distance)
          severity error;
      end if;
    end loop;
    report label_text & " completed" severity note;
  end procedure;
begin
  dut : entity work.exp8 port map (X => X, R => R);

  stimulus : process
  begin
    -- Binary16 patterns for: 0, 1, -1, 2, -2, 0.5, -0.5, 3.
    check_vector(X, R,
      (x"0000",x"3C00",x"BC00",x"4000",x"C000",x"3800",x"B800",x"4200"),
      (x"3C00",x"4170",x"35E3",x"4764",x"3055",x"3E98",x"38DA",x"4D05"),
      "mixed-input test");

    -- Different lanes and positive/negative values in a second transaction.
    -- Includes -20 (underflow to 0) and +16 (overflow to infinity).
    check_vector(X, R,
      (x"4400",x"C400",x"4600",x"C600",x"4900",x"C900",x"CD00",x"4C00"),
      (x"52D3",x"24B0",x"5E4E",x"1914",x"7561",x"02FA",x"0000",x"7C00"),
      "range test");

    -- Positive and negative zero and infinities.
    check_vector(X, R,
      (x"0000",x"8000",x"7C00",x"FC00",x"0000",x"8000",x"7C00",x"FC00"),
      (x"3C00",x"3C00",x"7C00",x"0000",x"3C00",x"3C00",x"7C00",x"0000"),
      "special-input test");

    report "tb_exp8: all directed tests completed" severity note;
    wait;
  end process;
end architecture sim;
