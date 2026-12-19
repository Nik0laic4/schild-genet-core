-- Copyright (C) 2026 Aleksandr Irganov
-- SPDX-License-Identifier: GPL-2.0-only
--
-- Minimal usage example: build an IPv4 header and a UDP header, parse them
-- back, and check the round-trip (Build -> Parse restores the fields).

with Schild_Net_Build; use Schild_Net_Build;
with Interfaces;       use Interfaces;
with Schild_Net_Core;  use Schild_Net_Core;
with Ada.Text_IO;      use Ada.Text_IO;

procedure Demo is
   Buf : Byte_Array := (others => 0);
   Src : IPv4_Address := (16#C0#, 16#A8#, 16#04#, 16#02#);   -- 192.168.4.2
   Dst : IPv4_Address := (16#C0#, 16#A8#, 16#04#, 16#01#);   -- 192.168.4.1
   I   : IPv4_Header;
   U   : Udp_Header;
begin
   --  Build an IPv4 header (proto 17 = UDP) and a UDP header (sport 1234,
   --  dport 53, len 8), then parse both back.
   Build_Ipv4 (Buf, 16#0014#, 17, Src, Dst);
   Build_Udp  (Buf, 16#04D2#, 16#0035#, 16#0008#);

   I := Parse_Ipv4 (Buf, Buf'Length);
   U := Parse_Udp  (Buf, Buf'Length);

   --  Round-trip: the parsed fields are the built fields.
   pragma Assert (I.Proto = 17);
   pragma Assert (I.Src = Src and then I.Dst = Dst);
   pragma Assert (U.Sport = (16#04#, 16#D2#));   -- 1234
   pragma Assert (U.Dport = (16#00#, 16#35#));   -- 53
   pragma Assert (U.Len   = (16#00#, 16#08#));   -- 8

   Put_Line ("round-trip OK");
end Demo;
