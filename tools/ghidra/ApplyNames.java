// 按清单给函数、标签和 RAM 命名。参数: names.tsv
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.*;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*;
import java.util.*;

public class ApplyNames extends GhidraScript {
    @Override
    public void run() throws Exception {
        List<String[]> rows = new ArrayList<>();
        for (String l : Files.readAllLines(Paths.get(getScriptArgs()[0]))) rows.add(l.split("\t"));
        long lo = Long.MAX_VALUE, hi = 0;
        for (String[] r : rows) if (r[0].equals("ram")) {
            long a = Long.decode(r[1]); lo = Math.min(lo, a); hi = Math.max(hi, a);
        }
        lo &= ~0xFFFFFL; hi = (hi | 0xFFFFFL) + 1;
        if (currentProgram.getMemory().getBlock(toAddr(lo)) == null) {
            MemoryBlock b = currentProgram.getMemory().createUninitializedBlock("runtime_ram", toAddr(lo), hi - lo, false);
            b.setRead(true); b.setWrite(true);
        }
        // 先清掉上次导入的名字与注释（本工程里的用户符号都来自本脚本）
        List<ghidra.program.model.symbol.Symbol> old = new ArrayList<>();
        for (ghidra.program.model.symbol.Symbol s : currentProgram.getSymbolTable().getAllSymbols(false))
            if (s.getSource() == SourceType.USER_DEFINED) old.add(s);
        int removed = 0;
        for (ghidra.program.model.symbol.Symbol s : old) {
            Address at = s.getAddress();
            String c = getPlateComment(at);
            if (c != null && c.startsWith("[z9-firmware-toolkit]")) setPlateComment(at, null);
            // 函数符号不能 delete()，否则函数定义会一起消失；只把名字复原
            if (s.getObject() instanceof Function) { ((Function) s.getObject()).setName(null, SourceType.DEFAULT); removed++; }
            else if (s.delete()) removed++;
        }
        println("NAMES 清除旧符号 " + removed);
        int fn = 0, label = 0, made = 0, fail = 0;
        for (String[] r : rows) {
            Address a = toAddr(Long.decode(r[1]));
            try {
                if (!currentProgram.getMemory().contains(a)) { fail++; println("不在内存中 " + r[1]); continue; }
                Function f = getFunctionAt(a);
                if (f == null && r[0].equals("code") && r[3].equals("作者文档")) {
                    disassemble(a); f = createFunction(a, null); if (f != null) made++;
                }
                if (f != null) { f.setName(r[2], SourceType.USER_DEFINED); fn++; }
                else { createLabel(a, r[2], true, SourceType.USER_DEFINED); label++; }
                setPlateComment(a, "[z9-firmware-toolkit] " + r[3]);
            } catch (Exception e) { fail++; println("失败 " + r[1] + " " + e.getMessage()); }
        }
        println("NAMES 函数 " + fn + " 标签 " + label + " 新建函数 " + made + " 失败 " + fail);
    }
}
