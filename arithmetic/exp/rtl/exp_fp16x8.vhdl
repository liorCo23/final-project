
library ieee;
use ieee.std_logic_1164.all;

entity exp_fp16x8 is
    port (
        X : in  std_logic_vector(127 downto 0);
        R : out std_logic_vector(127 downto 0)
    );
end entity;

architecture rtl of exp_fp16x8 is
begin

    gen_exp : for i in 0 to 7 generate
        exp_inst : entity work.IEEEFPExp_5_10_comb_uid2
            port map (
                X => X(16*i+15 downto 16*i),
                R => R(16*i+15 downto 16*i)
            );
    end generate;

end architecture;
