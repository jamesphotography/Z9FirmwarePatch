// 统计函数、字符串及被代码引用的字符串。参数: 输出文件
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.*;
import ghidra.program.model.symbol.*;
import java.io.PrintWriter;

public class Stats extends GhidraScript {
    @Override
    public void run() throws Exception {
        long strings = 0, refd = 0, fromCode = 0, ins = currentProgram.getListing().getNumInstructions();
        FunctionManager fm = currentProgram.getFunctionManager();
        try (PrintWriter o = new PrintWriter(getScriptArgs()[0], "UTF-8")) {
            DataIterator it = currentProgram.getListing().getDefinedData(true);
            while (it.hasNext() && !monitor.isCancelled()) {
                Data d = it.next();
                if (!d.hasStringValue()) continue;
                strings++;
                boolean any = false, code = false;
                for (Reference r : getReferencesTo(d.getAddress())) {
                    any = true;
                    if (fm.getFunctionContaining(r.getFromAddress()) != null) code = true;
                }
                if (any) refd++;
                if (code) fromCode++;
            }
            o.println("基址 " + currentProgram.getImageBase() + " 语言 " + currentProgram.getLanguageID());
            o.println("函数 " + fm.getFunctionCount() + " 指令 " + ins);
            o.println("字符串 " + strings + " 有引用 " + refd + " 被函数引用 " + fromCode);
        }
    }
}
