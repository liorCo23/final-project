library ieee;
use ieee.std_logic_1164.all;

-- Eight independent, combinational IEEE binary16 exponentials.
-- Lane i occupies X(16*i+15 downto 16*i) and R(16*i+15 downto 16*i).
entity exp8 is
  port (
    X : in  std_logic_vector(127 downto 0);
    R : out std_logic_vector(127 downto 0)
  );
end entity exp8;

architecture rtl of exp8 is
begin
  lanes : for i in 0 to 7 generate
    exp_i : entity work.IEEEFPExp_5_10_comb_uid2
      port map (
        X => X(16*i+15 downto 16*i),
        R => R(16*i+15 downto 16*i)
      );
  end generate lanes;
end architecture rtl;
