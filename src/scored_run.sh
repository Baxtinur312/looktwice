# scored_run.sh NAME PAGES(comma separated absolute paths) SEED_A ORDERS_A ORDERS_B SEED_C ORDERS_C PER_C   Runs sets A, B (left out if ORDERS_B is 0) and C one after the other with two processes. Calling it again continues at the next unfinished line.
cd "$(dirname "$0")/.."; N=$1; P=$2
go(){ for i in 0 1; do python3 src/bench.py runs/$1_$i.jsonl --pages "$P" --part $i/2 "${@:2}" >>runs/$1_$i.log 2>&1 & done; wait; }
date -u +"start %F %T" >>runs/$N.times
go ${N}A --kind order --modes full --seeds $3 --orders $4; date -u +"A done %F %T" >>runs/$N.times
if [ "$5" -gt 0 ]; then go ${N}B --kind order --modes nolive --seeds $3 --orders $5; date -u +"B done %F %T" >>runs/$N.times; fi
go ${N}C --kind timed --modes full,nolive --seeds $6 --orders $7 --per $8; date -u +"C done %F %T" >>runs/$N.times
