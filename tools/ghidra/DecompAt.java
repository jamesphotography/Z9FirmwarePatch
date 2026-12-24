// 按虚拟地址反编译一个或多个函数。参数: 输出文件 地址1 [地址2 ...]
import ghidra.app.decompiler.*;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import java.io.PrintWriter;

public class DecompAt extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        if (a.length < 2) throw new IllegalArgumentException("参数: 输出文件 地址...");
        DecompInterface d = new DecompInterface();
        try (PrintWriter out = new PrintWriter(a[0], "UTF-8")) {
            if (!d.openProgram(currentProgram)) throw new IllegalStateException(d.getLastMessage());
            for (int i = 1; i < a.length; i++) {
                Address at = toAddr(a[i]);
                Function f = getFunctionContaining(at);
                if (f == null) { disassemble(at); f = createFunction(at, null); }
                if (f == null) { out.println("// 无法在 " + a[i] + " 建立函数"); continue; }
                DecompileResults r = d.decompileFunction(f, 60, monitor);
                out.println("// ==== " + f.getName() + " @ " + f.getEntryPoint() + " (查询 " + a[i] + ")");
                out.println(r.decompileCompleted() ? r.getDecompiledFunction().getC() : "// 失败: " + r.getErrorMessage());
            }
        } finally { d.dispose(); }
    }
}
