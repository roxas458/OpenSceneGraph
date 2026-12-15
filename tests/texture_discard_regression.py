#!/usr/bin/env python3
"""Compile the real texture-discard implementation with isolated pool mocks."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
source = (ROOT / "src/osg/Texture.cpp").read_text()
method = re.search(
    r"(?m)^void TextureObjectSet::discardAllTextureObjects\(\)\n\{[\s\S]*?^\}",
    source,
).group(0)

harness = r"""
#include <cassert>
#include <vector>
namespace OpenThreads {
struct Mutex {};
template<class T> struct ScopedLock { explicit ScopedLock(T&) {} };
}
template<class T> struct ref_ptr {
    T* p;
    ref_ptr(T* v): p(v) {}
    T* operator->() const { return p; }
    bool valid() const { return p != nullptr; }
};
struct Texture {
    struct TextureObject {
        TextureObject* _next = nullptr;
        Texture* texture = nullptr;
        Texture* getTexture() { return texture; }
    };
    bool attached = true;
    void setTextureObject(unsigned, TextureObject* object) { attached = object != nullptr; }
};
struct Manager {
    unsigned active = 0, orphaned = 0, bytes = 0, deleted = 0;
    unsigned& getCurrTexturePoolSize() { return bytes; }
    unsigned& getNumberActiveTextureObjects() { return active; }
    unsigned& getNumberOrphanedTextureObjects() { return orphaned; }
    unsigned& getNumberDeleted() { return deleted; }
};
struct TextureObjectSet {
    OpenThreads::Mutex _mutex;
    Manager* _parent;
    struct Profile { unsigned _size = 32; } _profile;
    unsigned _numOfTextureObjects = 0, _contextID = 0;
    Texture::TextureObject *_head = nullptr, *_tail = nullptr;
    std::vector<Texture::TextureObject*> _orphanedTextureObjects, _pendingOrphanedTextureObjects;
    explicit TextureObjectSet(Manager* m): _parent(m) {}
    void discardAllTextureObjects();
};
"""
harness += method + r"""
int main() {
    Manager manager;
    manager.active = 4;
    manager.orphaned = 3;
    manager.bytes = 224;
    manager.deleted = 9;
    TextureObjectSet set(&manager);
    Texture texture;
    Texture::TextureObject active, pending, orphan;
    active.texture = &texture;
    active._next = &pending;
    set._head = &active;
    set._tail = &pending;
    set._pendingOrphanedTextureObjects.push_back(&pending);
    set._orphanedTextureObjects.push_back(&orphan);
    set._numOfTextureObjects = 3;
    set.discardAllTextureObjects();
    assert(!texture.attached);
    assert(manager.active == 2 && manager.orphaned == 2);
    assert(manager.bytes == 128 && manager.deleted == 12);
    assert(!set._head && !set._tail && set._numOfTextureObjects == 0);
    assert(set._pendingOrphanedTextureObjects.empty() && set._orphanedTextureObjects.empty());
    set.discardAllTextureObjects();
    assert(manager.active == 2 && manager.orphaned == 2);
    assert(manager.bytes == 128 && manager.deleted == 12);
}
"""
with tempfile.TemporaryDirectory() as work:
    cpp = Path(work) / "discard.cpp"
    exe = Path(work) / "discard-test"
    cpp.write_text(harness)
    subprocess.run([os.environ.get("CXX", "c++"), "-std=c++11",
                    str(cpp), "-o", str(exe)], check=True)
    subprocess.run([str(exe)], check=True)
print("PASS: mixed active/pending/orphaned texture discard and repeated discard")
