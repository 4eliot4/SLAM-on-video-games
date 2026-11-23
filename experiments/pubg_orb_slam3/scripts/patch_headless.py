from pathlib import Path
root=Path(__file__).resolve().parents[1]/'vendor'/'ORB_SLAM3'
path=root/'include'/'Map.h'
s=path.read_text().replace('#include <pangolin/pangolin.h>', '// Pangolin is unused by the Map data structure.').replace('GLubyte','unsigned char')
path.write_text(s)
for path in root.rglob('*'):
    if path.suffix in {'.h','.cc','.cpp'}:
        s=path.read_text()
        updated=s.replace('<stdint-gcc.h>','<cstdint>')
        if updated!=s:path.write_text(updated)
path=root/'include'/'MapDrawer.h'
s=path.read_text().replace('#include<pangolin/pangolin.h>', 'namespace pangolin { struct OpenGlMatrix; } // headless: declaration only')
path.write_text(s)
for path in (root/'Thirdparty'/'g2o'/'g2o').rglob('*.h'):
    s=path.read_text()
    updated=s.replace('<tr1/unordered_map>','<unordered_map>').replace('<tr1/memory>','<memory>').replace('std::tr1::','std::')
    if updated!=s:path.write_text(updated)
path=root/'src'/'System.cc'
s=path.read_text().replace('#include <pangolin/pangolin.h>', '// Headless build: Pangolin display is disabled.')
if 'System::WorkersFinishedForDiagnostics' not in s:
    s=s.replace('Verbose::eLevel Verbose::th', 'bool System::WorkersFinishedForDiagnostics() { return mpLocalMapper->isFinished() && mpLoopCloser->isFinished() && !mpLoopCloser->isRunningGBA(); }\n\nVerbose::eLevel Verbose::th')
path.write_text(s)
path=root/'include'/'System.h'
s=path.read_text()
if 'GetAtlasForDiagnostics' not in s:
    s=s.replace('int GetTrackingState();', 'int GetTrackingState();\n    Atlas* GetAtlasForDiagnostics() { return mpAtlas; }')
if 'WorkersFinishedForDiagnostics' not in s:
    s=s.replace('int GetTrackingState();', 'int GetTrackingState();\n    bool WorkersFinishedForDiagnostics();')
path.write_text(s)

path=root/"src"/"Map.cc"
s=path.read_text().replace("GLubyte","unsigned char")
path.write_text(s)

path=root/"src"/"LoopClosing.cc"
s=path.read_text().replace("mnFullBAIdx++;", "mnFullBAIdx = true; // C++17: preserve original bool++ semantics")
path.write_text(s)
