<?php
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;
?><!doctype html>
<html lang="<?php echo $lang; ?>"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title><?php echo $site; ?> · MR FreeMirror for Freenet</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:760px;padding:4vw 22px 60px;background:#faf9f4;color:#142941;font:19px/1.65 Georgia,serif;overflow-wrap:anywhere}
header,footer,small,time,summary,aside{font:600 13px/1.6 system-ui,sans-serif;letter-spacing:.06em}
header,footer{display:flex;justify-content:space-between;flex-wrap:wrap;border-top:4px solid;padding:14px 0}
h1{font-size:clamp(35px,8vw,72px);line-height:1.04;letter-spacing:-.05em;margin:28px 0}
h2{font-size:clamp(24px,4vw,36px);line-height:1.2;letter-spacing:-.02em;margin:12px 0 25px}
time,small,summary,aside{color:#08665c}summary{cursor:pointer;padding:12px 0}summary:hover{text-decoration:underline}
article{border-top:1px solid #aeb8bb;padding:24px 0}footer{margin-top:42px}
</style></head><body>
<header><span><?php echo $it?'EDIZIONE TESTUALE':'TEXT EDITION'; ?></span><span>MR FreeMirror for Freenet</span></header>
<h1><?php echo $site; ?></h1>
<aside><?php echo count($posts); ?> <?php echo $it?(count($posts)===1?'ARTICOLO':'ARTICOLI').' · LETTURA OFFLINE':(count($posts)===1?'POST':'POSTS').' · OFFLINE READING'; ?></aside>
<main>
<?php foreach($posts as $i=>$post_item):
$body = prose($post_item->post_content);
if (!$body) { ob_end_clean(); return new \WP_Error('body',ui('No text or unsupported blocks. Change your selection.','Testo assente o blocchi non supportati. Modifica la selezione.')); }
?>
<article><time><?php echo esc_html(substr($post_item->post_date,0,10)); ?></time>
<h2><?php echo esc_html($post_item->post_title); ?></h2>
<details <?php if(!$i) echo 'open'; ?>><summary><?php echo $it?'Testo dell’articolo':'Read article'; ?></summary>
<?php echo $body; ?></details></article>
<?php endforeach; ?>
</main><footer><span><?php echo $site; ?></span><span>MR FreeMirror for Freenet<br>Riccardo Marino</span></footer>
</body></html>
