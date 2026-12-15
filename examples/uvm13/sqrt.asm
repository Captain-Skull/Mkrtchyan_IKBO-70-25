; sqrt берёт адрес из r2, операнд из памяти, результат пишет в r3.
load r0, 2
write r0, 1000
load r2, 1000
sqrt r3, r2
write r3, 1001
