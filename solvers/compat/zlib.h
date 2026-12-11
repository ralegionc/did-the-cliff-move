/* Tiny zlib stand-in: plain (uncompressed) files only, via stdio.
   MiniSat 2.2 and Glucose only use gzopen/gzdopen/gzread/gzclose to read DIMACS. */
#ifndef CLIFF_ZLIB_SHIM_H
#define CLIFF_ZLIB_SHIM_H
#include <stdio.h>
#include <fcntl.h>
#include <io.h>
typedef FILE *gzFile;
static inline gzFile gzopen(const char *path, const char *mode) { return fopen(path, mode); }
static inline gzFile gzdopen(int fd, const char *mode) {
  if (fd == 0) { _setmode(0, _O_BINARY); return stdin; }
  return _fdopen(fd, mode);
}
static inline int gzread(gzFile f, void *buf, unsigned len) { return (int)fread(buf, 1, len, f); }
static inline int gzclose(gzFile f) { return f == stdin ? 0 : fclose(f); }
#endif
