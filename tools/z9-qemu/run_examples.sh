cd ~/z9 && . z9-qemu/.venv/bin/activate
export Z9M_TOOLS=~/z9/z9m/tools QMENU_RAW=~/z9/fw/z9-14bit.raw QMENU_RUNS=~/z9/runs
run(){ n=$1; img=$2; shift 2; QMENU_LOCK=~/z9/$n.lock timeout 560 python qmenu/qmenu.py run --qemu ~/z9/build/build/qemu-system-aarch64 --image ~/z9/fw/$img.bin --out ~/z9/runs/$n --ocr --gap-seconds 0.6 "$@" > ~/z9/$n.log 2>&1; echo "$n exit $?"; }
run ogfix3 final40 --actions 'menu,menu,menu,left,left,down,right,down*5,ok,up*6,ok,ok,down,ok,down*19,ok,ok' --probe 'fmt=0xA03F31AFC,nsize=0xA03F31D5C,nfps=0xA03F31D64,sz1=0xA03F31AEC' &
run ltreopen final35 --actions 'menu,menu,menu,left,left,down,right,down*5,ok,up*3,ok,ok,ok' --probe 'format=0xA03F31AFC,grade=0xA03F31B18,tier=0xA03F31B1C' &
wait
for n in ogfix3 ltreopen; do echo "== $n"; tail -4 $n.log | cut -c1-200; grep -E '"result"' runs/$n/qmenu_report.json; ls runs/$n/run/*.png | wc -l; done
