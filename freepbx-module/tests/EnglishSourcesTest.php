<?php
$root = dirname(__DIR__);
$files = new AppendIterator();
foreach (is_link($root . '/engine') ? [$root, $root . '/engine'] : [$root] as $dir) {
    $files->append(new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS)));
}
foreach ($files as $file) {
    if ($file->isLink() || !$file->isFile() || !preg_match('/\.(php|md|sh|xml|json|conf|service|svg|js|css|html|txt|sha256)$/i', $file->getFilename())) {
        continue;
    }
    $text = file_get_contents($file->getPathname());
    if ($text === false || preg_match('/[\p{Arabic}\x{0600}-\x{06FF}]/u', $text) !== 0) {
        fwrite(STDERR, "Use English UTF-8 text or Unicode escapes for test data: $file\n");
        exit(1);
    }
}
echo "EnglishSourcesTest OK\n";
