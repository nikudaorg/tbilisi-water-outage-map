#!/bin/bash
one() { id=$1; a=$((3600000000+id)); out=/tmp/streets_$id.json; [ -s $out ] && grep -q '"type": "way"' $out && return; /tmp/ovp2.sh $out "[out:json][timeout:240];area($a)->.t;way(area.t)[\"highway\"][\"name\"];out tags geom;"; }
for id in 11300445 11300446 11300449 13438808 13438809 13438810 13438811 13438812; do one $id & sleep 20; done; wait; echo ALLDONE
