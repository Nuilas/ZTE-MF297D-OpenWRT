#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Reduce duplicate Status polling; stage overrides for existing LuCI packages."""
from pathlib import Path
import argparse
import os

THERMAL = r'''
// MF297D cached thermal discovery: types are static; temperatures refresh at 10s.
var zoneCache = [], zoneUntil = 0, zonePending = null;
var thermalCache = [], thermalUntil = 0, thermalPending = null;
function thermalZones() {
 if (zonePending) return zonePending;
 if (Date.now() < zoneUntil) return Promise.resolve(zoneCache);
 zonePending = fs.list(THERMAL).then(function(dirs) {
  return Promise.all(dirs.filter(function(d) {
   return /^thermal_zone[0-9]+$/.test(d.name);
  }).map(function(d) {
   return L.resolveDefault(fs.read(THERMAL+'/'+d.name+'/type'), null).then(function(type) {
    return type ? {name:d.name, type:type.trim()} : null;
   });
  }));
 }).then(function(zones) {
  zoneCache = zones.filter(function(z) { return z !== null; });
  zoneUntil = Date.now() + 60000;
  zonePending = null;
  return zoneCache;
 }, function() { zonePending = null; return zoneCache; });
 return zonePending;
}
function readThermal() {
 if (thermalPending) return thermalPending;
 if (Date.now() < thermalUntil) return Promise.resolve(thermalCache);
 thermalPending = thermalZones().then(function(zones) {
  return Promise.all(zones.map(function(z) {
   return L.resolveDefault(fs.read(THERMAL+'/'+z.name+'/temp'), null).then(function(raw) {
    var t = parseInt(raw, 10);
    return isNaN(t) ? null : {type:z.type, temp:t/1000};
   });
  }));
 }).then(function(zones) {
  var groups = BLOCKS.map(function(b) { return {title:b[1], temps:[]}; });
  zones.forEach(function(z) {
   if (!z) return;
   for (var i=0; i<BLOCKS.length; i++) {
    if (BLOCKS[i][0].test(z.type)) { groups[i].temps.push(z.temp); break; }
   }
  });
  thermalCache = groups.filter(function(g) { return g.temps.length; });
  thermalUntil = Date.now() + 10000;
  thermalPending = null;
  return thermalCache;
 }, function() { thermalPending = null; return thermalCache; });
 return thermalPending;
}
'''


def patch_nss(text):
    if '// MF297D cached thermal discovery' in text:
        return text
    start = text.index('function readThermal()')
    end = text.index('function deg(', start)
    return text[:start] + THERMAL + '\n' + text[end:]


def patch_traffic(text):
    marker = '// MF297D: use the Status overview poll only; no second traffic timer.'
    if marker in text:
        return text
    start = text.index('\t\tif (!_pollAdded) {')
    end = text.index('\n\t\treturn container;', start)
    block = text[start:end]
    if 'L.Poll.add(' not in block or '}, 2);' not in block:
        raise ValueError('Unrecognised traffic poll block')
    text = text[:start] + '\t\t' + marker + '\n' + text[end:]
    needle = '\tload() {\n'
    if text.count(needle) != 1:
        raise ValueError('Unrecognised traffic load function')
    text = text.replace(needle, needle + '\t\tmaybeRefreshIp();\n', 1)
    text = text.replace('let _pollAdded  = false;\n', '')
    return text


def stage(tree):
    relative = Path('www/luci-static/resources/view/status/include')
    for name, patch in [('16_nss_offload.js', patch_nss), ('08_stats.js', patch_traffic)]:
        target = tree/'files'/relative/name
        source = target if target.is_file() else None
        if source is None:
            for base in [tree/'package', tree/'feeds']:
                for directory, dirs, files in os.walk(base):
                    dirs[:] = [d for d in dirs if d not in ('.git', 'node_modules')]
                    if name in files:
                        source = Path(directory)/name
                        break
                if source:
                    break
        if source is None:
            print('Status component not present; skipped:', name)
            continue
        try:
            updated = patch(source.read_text(encoding='utf-8'))
        except ValueError as error:
            raise ValueError(str(source) + ': ' + str(error)) from error
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(updated, encoding='utf-8')
        print('Status polling override ready:', name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    stage(parser.parse_args().tree.resolve())
