<?php
/**
 * Plugin Name: MR FreeMirror for Freenet
 * Text Domain: mr-freemirror
 * Description: Create text editions of public WordPress posts for Freenet.
 * Version: 0.6.0
 * Author: Riccardo Marino
 * Author URI: https://www.riccardomarino.net/
 * Requires PHP: 7.4
 * Requires at least: 6.2
 * License: GPL-2.0-or-later
 * Update URI: false
 */
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;

require_once __DIR__.'/migration.php';
require_once __DIR__.'/language.php';
require_once __DIR__.'/agent.php';
require_once __DIR__.'/badge.php';
require_once __DIR__.'/public.php';
function eligible($post) {
    return $post instanceof \WP_Post && $post->post_type === 'post'
        && $post->post_status === 'publish' && $post->post_password === ''
        && is_post_publicly_viewable($post);
}
function articles($ids) {
    $out = [];
    foreach (array_slice(array_unique(array_map('absint', (array)$ids)),0,20) as $id) {
        if (!$id) continue;
        $post = get_post($id);
        if (eligible($post)) $out[] = $post;
    }
    return $out;
}
// Only literal editorial blocks. Never run dynamic blocks, embeds or shortcodes.
function prose($raw) {
    $html = '';
    foreach (parse_blocks($raw) as $block) {
        if (!in_array($block['blockName'], [null,'core/freeform','core/html','core/paragraph','core/heading','core/list','core/quote','core/table','core/preformatted','core/verse'],true)) continue;
        $piece = serialize_block($block);
        $piece = preg_replace('~<!--.*?-->|<(script|style|template|svg|iframe|figure|form|noscript)\b[^>]*>.*?</\1\s*>~is','',$piece);
        if ($block['blockName']==='core/html') {
            // Do not invoke WordPress shortcode callbacks or alter array notation.
            $piece=preg_replace('~\[/?[A-Za-z_][A-Za-z0-9_-]*(?:\s+[a-zA-Z_][-\w]*=[^\]]*)?/?\]~','',$piece);
        } elseif (preg_match('~\[/?[a-zA-Z_][^\]]*\]~', $piece)) continue;
        $piece = preg_replace('~<br\s*/?>~i',"\n",$piece);
        $piece = preg_replace('~</?(?:p|div|li|h[1-6]|tr|blockquote|pre)\b[^>]*>~i',"\n",$piece);
        $piece = preg_replace('~</t[dh]>~i',' · ',$piece);
        foreach (preg_split('/\R/u',wp_strip_all_tags($piece)) ?: [] as $line) {
            $line = trim(html_entity_decode($line,ENT_QUOTES|ENT_HTML5,'UTF-8'));
            if ($line !== '') $html .= '<p>'.esc_html($line)."</p>\n";
        }
    }
    return $html;
}
function edition($ids) {
    $posts = articles($ids);
    if (!$posts) return new \WP_Error('empty',ui('Select at least one public post without a password.','Seleziona almeno un articolo pubblico senza password.'));
    $site = esc_html(get_bloginfo('name'));
    $lang = esc_attr(get_bloginfo('language'));
    $it = strtolower(substr($lang,0,2))==='it';
    ob_start();
    $result = include __DIR__.'/edition.php';
    if (is_wp_error($result)) return $result;
    $html = ob_get_clean();
    if (strlen($html)>3000000) return new \WP_Error('size',ui('HTML exceeds 3 MB. Select fewer posts.','Oltre 3 MB di HTML. Riduci la selezione.'));
    return $html;
}
add_action('admin_menu',function(){
    add_management_page('MR FreeMirror for Freenet','MR FreeMirror for Freenet','manage_options','mr-freemirror',__NAMESPACE__.'\\screen');
});
function screen() {
    if (!current_user_can('manage_options')) return;
    $saved = (array)get_option('mrfm_selection',[]);
    $posts = get_posts(['numberposts'=>50,'post_status'=>'publish','has_password'=>false,'orderby'=>'date']);
    $all = array_unique(array_merge($saved,wp_list_pluck($posts,'ID')));
    $all = array_filter(array_map('get_post',$all),__NAMESPACE__.'\\eligible');
    ?>
    <div class="wrap" style="max-width:900px">
    <?php language_picker(); ?><h1>MR FreeMirror for Freenet <small>0.6.0</small></h1>
    <?php public_panel(); ?>
    <div style="background:#10273c;color:white;padding:22px;margin:16px 0;border-radius:8px">
    <strong style="color:#8de2d1;letter-spacing:2px">Riccardo Marino · SenzaDistanza.it</strong>
    <h2 style="color:white;font-size:23px"><?php echo esc_html(ui('Edition for','Edizione di')); ?> <?php echo esc_html(get_bloginfo('name')); ?></h2>
    <?php echo esc_html(ui('Text only · Local node · Checks every 5 minutes · Independent project','Solo testo · Nodo locale · Controllo ogni 5 minuti · Progetto indipendente per Freenet')); ?></div>
    <?php panel(); if(isset($_GET['saved'])) echo '<p role="status"> '.esc_html(ui('Selection saved.','Selezione salvata.')).'</p>'; ?>
    <p><?php echo esc_html(ui('Select up to 20 posts from your saved selection and the 50 most recent posts. Preview before sharing. Complex blocks, images and links may be omitted.','Seleziona fino a 20 articoli tra gli ultimi 50 e quelli salvati. Verifica l’anteprima prima di distribuire i contenuti. Blocchi complessi, immagini e collegamenti possono essere omessi.')); ?></p>
    <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
    <?php wp_nonce_field('mrfm_build'); ?>
    <input type="hidden" name="action" value="mrfm_build">
    <div style="max-height:42vh;overflow:auto;background:white;border:1px solid #ccd0d4">
    <?php foreach($all as $p): ?>
    <label style="display:block;padding:12px;border-bottom:1px solid #eee">
    <input type="checkbox" name="ids[]" value="<?php echo (int)$p->ID; ?>" <?php checked(in_array($p->ID,$saved,true)); ?>>
    <?php echo esc_html(substr($p->post_date,0,10).' · '.$p->post_title); ?></label>
    <?php endforeach; ?></div>
    <p><button class="button" name="mode" value="save"><?php echo esc_html(ui('Save selection','Salva selezione')); ?></button>
    <button class="button" name="mode" value="view" formtarget="_blank"><?php echo esc_html(ui('Preview','Anteprima')); ?></button>
    <button class="button button-primary" name="mode" value="download"><?php echo esc_html(ui('Download index.html','Scarica index.html')); ?></button>
    <button class="button button-primary" name="mode" value="queue"><?php echo esc_html(ui('Send to local Freenet','Pubblica su Freenet locale')); ?></button></p>
    <p><?php echo esc_html(ui('The download includes the checked posts. Save your selection before using WP-CLI. The node computer signs and publishes the edition.','Il download usa le caselle selezionate. Per WP-CLI salva prima la selezione. La firma e la pubblicazione avvengono sul computer che gestisce il nodo.')); ?></p>
    </form><?php badge_panel(); ?></div><?php
}
add_action('admin_post_mrfm_build',function(){
    if (!current_user_can('manage_options')) wp_die(ui('Access denied.','Accesso negato.'),'',['response'=>403]);
    check_admin_referer('mrfm_build');
    $mode = sanitize_key($_POST['mode']??'');
    $ids = array_filter((array)($_POST['ids']??[]),'is_scalar');
    if(count($ids)>20) wp_die(ui('Select up to 20 posts.','Massimo 20 articoli.'));
    if ($mode==='queue') {
        plan('manual', $ids);
        go_back();
    }
    if ($mode==='save') {
        update_option('mrfm_selection',wp_list_pluck(articles($ids),'ID'),false);
        wp_safe_redirect(admin_url('tools.php?page=mr-freemirror&saved=1'));
        exit;
    }
    $html = edition($ids);
    if(is_wp_error($html)) wp_die(esc_html($html->get_error_message()));
    nocache_headers();
    header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; sandbox");
    header('Content-Type: text/html; charset=UTF-8');
    if($mode==='download') header('Content-Disposition: attachment; filename="index.html"');
    echo $html;
    exit;
});
if (defined('WP_CLI') && WP_CLI) {
    \WP_CLI::add_command('freemirror export',function(){
        $html = edition(get_option('mrfm_selection',[]));
        if(is_wp_error($html)) \WP_CLI::error($html->get_error_message());
        echo $html;
    });
}
