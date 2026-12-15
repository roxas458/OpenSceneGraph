#!/usr/bin/env python3
"""Exercise the actual texture pool helpers in a standalone C++ harness."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
source = (root / "src/osg/Texture.cpp").read_text()
header = (root / "include/osg/Texture").read_text()
image = (root / "src/osg/Image.cpp").read_text()
space = re.search(r"(?m)^bool TextureObjectSet::makeSpace\(unsigned int& size\)\n\{[\s\S]*?^\}", source).group()
budget = re.search(r"bool hasSpace\(unsigned int size\) const \{[^\n]+\}", header).group()
levels = re.search(r"(?m)^int Image::computeNumberOfMipmapLevels\(int s,int t, int r\)\n\{[\s\S]*?^\}", image).group()
harness = r"""
#include <cassert>
#include <limits>
#include <list>
#include <algorithm>
typedef unsigned int GLuint;
static unsigned deletions = 0;
void glDeleteTextures(int count, GLuint*) { deletions += count; }
namespace OpenThreads {
struct Mutex {};
template<class T> struct ScopedLock { explicit ScopedLock(T&) {} };
}
template<class T> T maximum(T a, T b) { return std::max(a, b); }
struct Image { static int computeNumberOfMipmapLevels(int, int, int); };
struct Manager {
    unsigned _currTexturePoolSize = 0, _maxTexturePoolSize = 0;
    unsigned orphaned = 0, deleted = 0;
    unsigned& getCurrTexturePoolSize() { return _currTexturePoolSize; }
    unsigned& getNumberOrphanedTextureObjects() { return orphaned; }
    unsigned& getNumberDeleted() { return deleted; }
"""
harness += budget + r"""
};
struct Texture { unsigned id() const { return 1; } };
struct TextureObjectSet {
    OpenThreads::Mutex _mutex;
    Manager* _parent;
    struct Profile { unsigned _size = 32; } _profile;
    unsigned _numOfTextureObjects = 0;
    std::list<Texture*> _pendingOrphanedTextureObjects, _orphanedTextureObjects;
    explicit TextureObjectSet(Manager* p): _parent(p) {}
    void handlePendingOrphandedTextureObjects() {
        _parent->orphaned += _pendingOrphanedTextureObjects.size();
        _orphanedTextureObjects.splice(_orphanedTextureObjects.end(), _pendingOrphanedTextureObjects);
    }
    bool makeSpace(unsigned int& size);
};
"""
harness += space + "\n" + levels + r"""
int main() {
    Manager m;
    const unsigned limit = (std::numeric_limits<unsigned>::max)();
    m._maxTexturePoolSize = limit;
    m._currTexturePoolSize = limit - 4;
    assert(m.hasSpace(4));
    assert(!m.hasSpace(5));
    m._maxTexturePoolSize = 16;
    assert(!m.hasSpace(0));
    m._currTexturePoolSize = 96;
    m.orphaned = 3;
    Texture a, b, c;
    TextureObjectSet set(&m);
    set._orphanedTextureObjects = {&a, &b, &c};
    set._numOfTextureObjects = 3;
    unsigned needed = 33;
    assert(set.makeSpace(needed));
    assert(needed == 0 && deletions == 2 && set._numOfTextureObjects == 1);
    assert(m._currTexturePoolSize == 32 && m.orphaned == 1 && m.deleted == 2);
    needed = 0;
    assert(set.makeSpace(needed) && deletions == 2);
    needed = 64;
    assert(!set.makeSpace(needed) && needed == 32 && deletions == 3);
    assert(m._currTexturePoolSize == 0 && m.orphaned == 0);
    assert(Image::computeNumberOfMipmapLevels(3, 5, 1) == 3);
    assert(Image::computeNumberOfMipmapLevels(1024, 1, 1) == 11);
    assert(Image::computeNumberOfMipmapLevels(1, 1, 1) == 1);
}
"""
with tempfile.TemporaryDirectory() as work:
    cpp = Path(work) / "pool.cpp"
    exe = Path(work) / "pool-test"
    cpp.write_text(harness)
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++11", str(cpp), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("PASS: budget overflow, selective eviction, and NPOT mip levels")
