; Исходный массив [3, 5, 8] начинается с адреса 1000.
load r0, 3
write r0, 1000
load r0, 5
write r0, 1001
load r0, 8
write r0, 1002
; Копия начинается с адреса 1010.
read r1, 1000
write r1, 1010
read r1, 1001
write r1, 1011
read r1, 1002
write r1, 1012
