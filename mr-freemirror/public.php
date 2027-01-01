<?php
namespace RiccardoMarino\MRFreeMirror;
defined('ABSPATH') || exit;

// The Mac must also explicitly enable this site. No signing key on WordPress.
function public_panel(){
    $paused=get_option('mrfm_public_hold','0')==='1';
    $report=get_option('mrfm_public_report',[]);
    $mode=get_option('mrfm_plan',[])['mode']??'off';
    $title=$paused||$mode!=='auto'?ui('Public updates paused','Aggiornamenti pubblici sospesi'):ui('Automatic plan · requires activation on the Mac','Piano automatico · richiede attivazione sul Mac');
    echo '<div style="background:white;padding:16px;border:1px solid #ccd0d4;margin:16px 0"><h2>Freenet · '.esc_html($title).'</h2>';
    echo '<p>'.esc_html(ui('Once enabled on the Mac, the automatic selection and edits may be distributed publicly at the configured interval. Copies can persist. Use only material intended for everyone. Manual selection and Pause stop new public sends.','Dopo l’attivazione sul Mac, la selezione automatica e le modifiche possono essere distribuite pubblicamente con la frequenza configurata. Le copie possono persistere. Includi solo materiale destinato a tutti. La selezione manuale e Pausa fermano i nuovi invii pubblici.')).'</p>';
    $labels=['remote'=>ui('Remote copy matched','Copia remota corrispondente'),'origin'=>ui('Origin only · remote check pending','Solo origine · verifica remota in attesa'),'error'=>ui('Check the Mac','Controlla il Mac'),'paused'=>ui('Paused','In pausa')];
    if(isset($labels[$report['status']??'']))echo '<p>'.esc_html(ui('Last public report','Ultimo rapporto pubblico').' · '.when($report['time']).' · '.$labels[$report['status']]).'</p>';
    else echo '<p>'.esc_html(ui('No public reports received','Nessun rapporto pubblico ricevuto')).'</p>';
    echo '<form method="post" action="'.esc_url(admin_url('admin-post.php')).'">';
    wp_nonce_field('mrfm_hold');
    echo '<input type="hidden" name="action" value="mrfm_hold"><button class="button" name="hold" value="'.($paused?'0':'1').'">'.esc_html($paused?ui('Allow public updates','Consenti aggiornamenti pubblici'):ui('Pause public updates only','Sospendi solo gli invii pubblici')).'</button></form></div>';
}
add_action('admin_post_mrfm_hold',function(){
    if(!current_user_can('manage_options'))wp_die('Forbidden','',['response'=>403]);
    check_admin_referer('mrfm_hold');
    update_option('mrfm_public_hold',($_POST['hold']??'')==='0'?'0':'1',false);
    go_back();
});
function public_check(){
    $status=$_POST['report']??'';
    if(in_array($status,['remote','origin','error','paused'],true)){
        update_option('mrfm_public_report',['status'=>$status,'time'=>time()],false);
        wp_send_json(['received'=>true]);
    }
    if(get_option('mrfm_public_hold','0')==='1'||(get_option('mrfm_plan',[])['mode']??'')!=='auto')
        wp_send_json(['mode'=>'off','public_api'=>1]);
    $job=payload();
    unset($job['html']);
    wp_send_json($job+['public_api'=>1]);
}
