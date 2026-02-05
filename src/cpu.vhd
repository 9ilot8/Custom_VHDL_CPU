-- cpu.vhd: Simple 8-bit CPU (BrainFuck interpreter)
-- Copyright (C) 2024 Brno University of Technology,
--                    Faculty of Information Technology
-- Author(s): Adam Taha <lxtahaa00@stud.fit.vutbr.cz>
--
library ieee;
use ieee.std_logic_1164.all;
use ieee.std_logic_arith.all;
use ieee.std_logic_unsigned.all;

-- ----------------------------------------------------------------------------
--                        Entity declaration
-- ----------------------------------------------------------------------------
entity cpu is
  port (
    CLK   : in std_logic;  -- hodinovy signal
    RESET : in std_logic;  -- asynchronni reset procesoru
    EN    : in std_logic;  -- povoleni cinnosti procesoru
  
    -- synchronni pamet RAM
    DATA_ADDR  : out std_logic_vector(12 downto 0); -- adresa do pameti
    DATA_WDATA : out std_logic_vector(7 downto 0); -- mem[DATA_ADDR] <- DATA_WDATA pokud DATA_EN='1'
    DATA_RDATA : in std_logic_vector(7 downto 0);  -- DATA_RDATA <- ram[DATA_ADDR] pokud DATA_EN='1'
    DATA_RDWR  : out std_logic;                    -- cteni (1) / zapis (0)
    DATA_EN    : out std_logic;                    -- povoleni cinnosti
    
    -- vstupni port
    IN_DATA   : in std_logic_vector(7 downto 0);   -- IN_DATA <- stav klavesnice pokud IN_VLD='1' a IN_REQ='1'
    IN_VLD    : in std_logic;                      -- data platna
    IN_REQ    : out std_logic;                     -- pozadavek na vstup data
    
    -- vystupni port
    OUT_DATA : out  std_logic_vector(7 downto 0);  -- zapisovana data
    OUT_BUSY : in std_logic;                       -- LCD je zaneprazdnen (1), nelze zapisovat
    OUT_INV  : out std_logic;                      -- pozadavek na aktivaci inverzniho zobrazeni (1)
    OUT_WE   : out std_logic;                      -- LCD <- OUT_DATA pokud OUT_WE='1' a OUT_BUSY='0'
 
    -- stavove signaly
    READY    : out std_logic;                      -- hodnota 1 znamena, ze byl procesor inicializovan a zacina vykonavat program
    DONE     : out std_logic                       -- hodnota 1 znamena, ze procesor ukoncil vykonavani programu (narazil na instrukci halt)
  );
 end cpu;


-- ----------------------------------------------------------------------------
--                      Architecture declaration
-- ----------------------------------------------------------------------------
architecture behavioral of cpu is
  -- program counter
  signal PC : std_logic_vector(12 downto 0);
  signal PC_INC : std_logic;
  signal PC_DEC : std_logic;

  -- pointer to data memory
  signal PTR : std_logic_vector(12 downto 0);
  signal PTR_INC : std_logic;
  signal PTR_DEC : std_logic;
  signal PTR_RESET : std_logic;

  -- memory offset
  signal X : std_logic_vector(12 downto 0);

  -- bracket balance counter
  signal CNT : signed (12 downto 0);
  signal CNT_INC : std_logic;
  signal CNT_DEC : std_logic;
  signal C : std_logic_vector(7 downto 0);

  -- helper variable
  signal TMP : std_logic_vector(7 downto 0);

  -- memory address multiplexer
  signal MX1 : std_logic;

  -- memory write value multiplexer
  signal MX2 : std_logic_vector(1 downto 0);

  -- FSM states
  type fsm_state is (
    DEFAULT,
    INITIAL,
    FETCH,
    DECODE,
    INCREMENT_POINTER, INCREMENT_CELL_READ,
    DECREMENT_POINTER, DECREMENT_CELL_READ,
    INCREMENT_CELL,
    DECREMENT_CELL,
    PRINT,
    READ,
    WHILE_START, WHILE_START2, WHILE_START3, WHILE_START4,
    WHILE_END, WHILE_END2, WHILE_END3, WHILE_END4,
    SAVE_CELL_TO_TMP_READ, SAVE_CELL_TO_TMP,
    LOAD_TMP_TO_CELL_WRITE,
    OTHER,
    HALT
  );
  signal STATE : fsm_state := DEFAULT;
  signal NEXT_STATE : fsm_state := DEFAULT;

begin
  -- Program counter process
  pc_process: process(CLK, RESET)
  begin
    if (RESET = '1') then
      PC <= (others => '0');
    elsif rising_edge(CLK) then
      if (PC_INC = '1') then
        PC <= PC + 1;
      elsif (PC_DEC = '1') then
        PC <= PC - 1;
      end if;
    end if;
  end process pc_process;

  -- Pointer to data memory process
  ptr_process: process(CLK, RESET)
  begin
    if (RESET = '1') then
      PTR <= (others => '0');
    elsif rising_edge(CLK) then
      if (PTR_INC = '1') then
        PTR <= PTR + 1;
        if (PTR < X) then
          PTR <= X + 1;
        end if;
      elsif (PTR_DEC = '1') then
        PTR <= PTR - 1;
        if (PTR = X) then
          PTR <= PTR - X;
          PTR <= PTR - 1;
        end if;
      elsif (PTR_RESET = '1') then
        PTR <= X + 1;
      end if;
    end if;
  end process ptr_process;

  -- Bracket balance counter process
  cnt_process: process(CLK, RESET)
  begin
    if (RESET = '1') then
      CNT <= (others => '0');
    elsif rising_edge(CLK) then
      if (CNT_INC = '1') then
        CNT <= CNT + 1;
      elsif (CNT_DEC = '1') then
        CNT <= CNT - 1;
      end if;
    end if;
  end process cnt_process;

  -- Multiplexer1 process selects between PTR and PC
  mx1_process: process(mx1, PTR, PC)
  begin
    if mx1 = '0' then
      DATA_ADDR <= PTR;
    else
      DATA_ADDR <= PC;
    end if;
  end process mx1_process;

  -- Multiplexer2 process selects what value will be written to memory
  mx2_process: process(mx2, DATA_RDATA, IN_DATA)
  begin
    if mx2 = "00" then
      DATA_WDATA <= IN_DATA;
    elsif mx2 = "01" then
      DATA_WDATA <= DATA_RDATA + 1;
    elsif mx2 = "10" then
      DATA_WDATA <= DATA_RDATA - 1;
    else
      DATA_WDATA <= (others => '0');
    end if;
  end process mx2_process;

  -- State process describes the state machine
  state_process: process(CLK, RESET, EN)
  begin
    if (RESET = '1') then
      STATE <= DEFAULT;
    elsif rising_edge(CLK) then
      if (EN = '1') then
        STATE <= NEXT_STATE;
      end if;
    end if;
  end process state_process;

  -- FSM process describes the states and their transitions
  fsm_process: process(STATE, DATA_RDATA, IN_VLD, OUT_BUSY, EN, CNT )
  begin
    -- default values
    OUT_DATA <= (others => '0');
    OUT_INV <= '0';
    PTR_INC <= '0';
    PTR_DEC <= '0';
    PTR_RESET <= '0';
    PC_INC <= '0';
    PC_DEC <= '0';
    CNT_INC <= '0';
    CNT_DEC <= '0';
    DATA_RDWR <= '1'; -- default to read
    DATA_EN <= '0';
    OUT_WE <= '0';
    IN_REQ <= '0';
    MX1 <= '0';
    MX2 <= "11";
    READY <= '0';
    DONE <= '0';
    case STATE is
      -- default state(reset)
      when DEFAULT =>
        X <= PTR;
        NEXT_STATE <= INITIAL;

      -- initial state
      when INITIAL =>
        READY <= '1';
        MX1 <= '0'; 
        DATA_EN <= '1';
        DATA_RDWR <= '1'; -- read
        if DATA_RDATA = x"40" then
          X <= PTR - 1;        
          NEXT_STATE <= FETCH;
        elsif PTR = x"1FFF" then -- 1Kb memory
          NEXT_STATE <= HALT;
        else
          PTR_INC <= '1';
          NEXT_STATE <= INITIAL;
        end if;

      -- fetch state
      when FETCH =>
        MX1 <= '1';
        DATA_EN <= '1';
        DATA_RDWR <= '1'; -- read
        NEXT_STATE <= DECODE;

      -- decode state
      when DECODE =>
        case DATA_RDATA is
          -- '>'
          when x"3E" =>
            NEXT_STATE <= INCREMENT_POINTER;
          -- '<'
          when x"3C" =>
            NEXT_STATE <= DECREMENT_POINTER;
          -- '+'
          when x"2B" =>
            NEXT_STATE <= INCREMENT_CELL_READ;
          -- '-'
          when x"2D" =>
            NEXT_STATE <= DECREMENT_CELL_READ;
          -- '.'
          when x"2E" =>
            MX1 <= '0';
            NEXT_STATE <= PRINT;
          -- ','
          when x"2C" =>
            NEXT_STATE <= READ;
          -- '['
          when x"5B" =>
            MX1 <= '0';
            NEXT_STATE <= WHILE_START;
          -- ']'
          when x"5D" =>
            MX1 <= '0';
            NEXT_STATE <= WHILE_END;
          -- '$'
          when x"24" =>
            NEXT_STATE <= SAVE_CELL_TO_TMP_READ;
          -- '!'
          when x"21" =>
            NEXT_STATE <= LOAD_TMP_TO_CELL_WRITE;
          -- '@'
          when x"40" =>
            NEXT_STATE <= HALT;
          -- other characters(comment)
          when others =>
            NEXT_STATE <= OTHER;
        end case;

      -- moves pointer to the right
      when INCREMENT_POINTER =>
        PTR_INC <= '1';
        PC_INC <= '1';
        NEXT_STATE <= FETCH;

      -- moves pointer to the left
      when DECREMENT_POINTER =>
        PTR_DEC <= '1';
        PC_INC <= '1';
        NEXT_STATE <= FETCH;
      
      -- increments value in memory
      when INCREMENT_CELL_READ =>
        DATA_RDWR <= '1'; -- read
        MX1 <= '0';
        DATA_EN <= '1';
        NEXT_STATE <= INCREMENT_CELL;
      when INCREMENT_CELL =>
        DATA_RDWR <= '0'; -- write
        PC_INC <= '1';
        MX1 <= '0';
        MX2 <= "01";
        DATA_EN <= '1';
        NEXT_STATE <= FETCH;

      -- decrements value in memory
      when DECREMENT_CELL_READ =>
        DATA_RDWR <= '1'; -- read
        MX1 <= '0';
        DATA_EN <= '1';
        NEXT_STATE <= DECREMENT_CELL;
      when DECREMENT_CELL =>
        DATA_RDWR <= '0'; -- write
        PC_INC <= '1';
        MX1 <= '0';
        MX2 <= "10";
        DATA_EN <= '1';
        NEXT_STATE <= FETCH;

      -- prints value in memory
      when PRINT =>
        MX1 <= '0';
        DATA_RDWR <= '1'; -- read
        DATA_EN <= '1';
        if OUT_BUSY = '0' then
          OUT_WE <= '1';
          OUT_DATA <= DATA_RDATA;
          PC_INC <= '1';
          NEXT_STATE <= FETCH;
        else
          NEXT_STATE <= PRINT;
        end if;

      -- reads value from input
      when READ =>
        MX1 <= '0';
        MX2 <= "00";
        IN_REQ <= '1';
        if IN_VLD = '1' then
          IN_REQ <= '0';
          DATA_RDWR <= '0'; -- write
          DATA_EN <= '1';
          PC_INC <= '1';
          NEXT_STATE <= FETCH;
        else
          NEXT_STATE <= READ;
        end if;

      -- while loop start '['
      when WHILE_START =>
        DATA_EN <= '1';
        PC_INC <= '1';
        DATA_RDWR <= '1'; -- read
        NEXT_STATE <= WHILE_START2;
      when WHILE_START2 =>
        DATA_EN <= '1';
        if (DATA_RDATA = 0) then
          CNT_INC <= '1';
          NEXT_STATE <= WHILE_START3;
        else
          NEXT_STATE <= FETCH;
        end if;
      when WHILE_START3 =>
        MX1 <= '1';
        DATA_EN <= '1';
        DATA_RDWR <= '1'; -- read
        NEXT_STATE <= WHILE_START4;
      when WHILE_START4 =>
        DATA_EN <= '1';
        if (CNT = 0) then
          NEXT_STATE <= FETCH;
        else
          PC_INC <= '1';
          if DATA_RDATA = x"5D" then 
            PC_INC <= '0';
            CNT_DEC <= '1';
          elsif DATA_RDATA = x"5B" then
            CNT_INC <= '1';
          end if;
          NEXT_STATE <= WHILE_START3;
        end if;
    
      -- while loop end ']'
      when WHILE_END =>
        MX1 <= '0';
        DATA_EN <= '1';
        DATA_RDWR <= '1'; -- read
        NEXT_STATE <= WHILE_END2;
      when WHILE_END2 =>
        if (DATA_RDATA = 0) then
          PC_INC <= '1';
          NEXT_STATE <= FETCH;
        else
          CNT_INC <= '1';
          PC_DEC <= '1';
          NEXT_STATE <= WHILE_END3;
        end if;
      when WHILE_END3 =>
        MX1 <= '1';
        DATA_EN <= '1';
        DATA_RDWR <= '1'; -- read
        NEXT_STATE <= WHILE_END4;
      when WHILE_END4 =>
        if (CNT = 0) then
          NEXT_STATE <= FETCH;
        else
          NEXT_STATE <= WHILE_END3;
        end if;
        if DATA_RDATA = x"5D" then
          CNT_INC <= '1';
        elsif DATA_RDATA = x"5B" then
          CNT_DEC <= '1';
        end if;
        if (CNT = 0) then
          PC_INC <= '1';
        else
          PC_DEC <= '1';
        end if;

      -- save cell to TMP ('$' opcode)
      when SAVE_CELL_TO_TMP_READ =>
        MX1 <= '0';  -- access data memory at PTR
        DATA_RDWR <= '1'; -- read
        DATA_EN <= '1';
        NEXT_STATE <= SAVE_CELL_TO_TMP;
      when SAVE_CELL_TO_TMP =>
        TMP <= DATA_RDATA;
        PC_INC <= '1';
        NEXT_STATE <= FETCH;

      -- load TMP to cell ('!' opcode)
      when LOAD_TMP_TO_CELL_WRITE =>
        MX1 <= '0';  -- access data memory at PTR
        DATA_WDATA <= TMP;
        DATA_RDWR <= '0'; -- write
        DATA_EN <= '1';
        PC_INC <= '1';
        NEXT_STATE <= FETCH;

      -- other characters
      when OTHER =>
        PC_INC <= '1';
        NEXT_STATE <= FETCH;

      -- halt '@'
      when HALT =>
        DONE <= '1';
        NEXT_STATE <= HALT;
    end case;
  end process fsm_process; 
end behavioral;
