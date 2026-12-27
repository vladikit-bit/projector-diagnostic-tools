// DEC33: same output format as DEC32_DumpAll, but SELF-DISASSEMBLING.
// Needed because the shipped dec33_realcode.txt has holes - notably
// 0x34000+, which is exactly where the DTS decoder pf_init (0x34204) lives.
//
// SND32 returned 0 instructions under `-noanalysis`: getInstructionAt() is null
// everywhere because nothing ever created instructions. DEC32 worked because its
// program had them. So here we call disassemble() ourselves, offset by offset,
// stepping by the real decoded length.
//
//@category AEON

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.Listing;
import ghidra.program.model.mem.Memory;

public class DEC33_DumpAll extends GhidraScript {

    private Listing listing;
    private Memory memory;

    private String bytesHex(Address a, int n) throws Exception {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < n; i++) {
            sb.append(String.format("%02x", memory.getByte(a.add(i)) & 0xFF));
        }
        return sb.toString();
    }

    @Override
    protected void run() throws Exception {
        listing = currentProgram.getListing();
        memory = currentProgram.getMemory();
        long max = memory.getMaxAddress().getOffset();
        println("### DEC33_DumpAll " + currentProgram.getName() + " max=0x" + Long.toHexString(max));

        long off = 0;
        long count = 0;
        long nulls = 0;
        while (off <= max) {
            Address a = toAddr(off);
            Instruction ins = listing.getInstructionAt(a);
            if (ins == null) {
                // disassemble() returns boolean; re-fetch the instruction it created
                if (disassemble(a)) {
                    ins = listing.getInstructionAt(a);
                }
                if (ins == null) {
                    // no instruction decodes here (data / padding) - step one byte
                    off += 1;
                    nulls++;
                    continue;
                }
            }
            int len = ins.getLength();
            if (len <= 0) { off += 1; nulls++; continue; }
            println(String.format("%06x %d %s | %s", off, len, ins.toString(), bytesHex(a, len)));
            count++;
            if (count % 100000 == 0) println("### progress " + count + " at 0x" + Long.toHexString(off));
            off += len;
        }
        println("### total instructions: " + count);
        println("### undecodable offsets: " + nulls);
        println("### END SND33");
    }
}
