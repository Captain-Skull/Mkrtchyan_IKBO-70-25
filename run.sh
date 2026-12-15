#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -z "${PYTHON:-}" ]; then
    PYTHON=python3
    if [ -x .venv/bin/python ]; then
        PYTHON=.venv/bin/python
    fi
fi
runner="$PWD/run.sh"
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"

case "${1:-}" in
    config) shift; exec "$PYTHON" -m config13 "$@" ;;
    assemble) shift; exec "$PYTHON" -m uvm13.assembler "$@" ;;
    interpret) shift; exec "$PYTHON" -m uvm13.interpreter "$@" ;;
    test) shift; exec "$PYTHON" -m unittest discover -s tests "$@" ;;
    demo)
        mkdir -p output
        for name in weather game network; do
            "$runner" config -i "examples/config13/$name.conf" \
                -o "output/$name.toml"
        done
        "$runner" assemble -i examples/uvm13/spec.asm -o output/spec.bin --test
        for name in copy sqrt squares mixed large; do
            start=1000
            end=1006
            case "$name" in
                copy) end=1012 ;;
                sqrt) end=1001 ;;
            esac
            "$runner" assemble -i "examples/uvm13/$name.asm" -o "output/$name.bin"
            "$runner" interpret -i "output/$name.bin" -o "output/$name.xml" \
                --start "$start" --end "$end"
        done
        ;;
    *)
        echo "Использование: ./run.sh {config|assemble|interpret|test|demo}"
        exit 2
        ;;
esac
