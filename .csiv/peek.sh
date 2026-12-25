#!/bin/bash
head -c 640 /tmp/m_m1a3.json
echo
echo "---- 关键字段 ----"
grep -o '"c": [0-9.]*' /tmp/m_m1a3.json | head -1
grep -o '"d": [0-9.]*' /tmp/m_m1a3.json | head -1
grep -o '"p": [0-9.]*' /tmp/m_m1a3.json | head -1
