// Package models — 由 v1.0.10 二进制的 gorm struct tag + 运行实例表结构恢复
// 字段类型按 SQLite 声明类型推断，非原始源码（原始类型信息在 stripped 二进制中已丢失）。
package models

// table fishclick
type FishClick struct {
	FishclickId         uint    `gorm:"column:fishclick_id" json:"fishclick_id"`
	FishclickUuid       string  `gorm:"column:fishclick_uuid" json:"fishclick_uuid"`
	FishclickType       string  `gorm:"column:fishclick_type" json:"fishclick_type"`
	FishclickWebUuid    string  `gorm:"column:fishclick_web_uuid" json:"fishclick_web_uuid"`
	FishclickMailUuid   string  `gorm:"column:fishclick_mail_uuid" json:"fishclick_mail_uuid"`
	FishclickTargetUuid string  `gorm:"column:fishclick_target_uuid" json:"fishclick_target_uuid"`
	FishclickName       string  `gorm:"column:fishclick_name" json:"fishclick_name"`
	FishclickPhone      string  `gorm:"column:fishclick_phone" json:"fishclick_phone"`
	FishclickMail       string  `gorm:"column:fishclick_mail" json:"fishclick_mail"`
	FishclickContent    string  `gorm:"column:fishclick_content" json:"fishclick_content"`
	FishclickFace       string  `gorm:"column:fishclick_face" json:"fishclick_face"`
	FishclickTimeCreate string  `gorm:"column:fishclick_time_create" json:"fishclick_time_create"`
	FishclickTimeRecord string  `gorm:"column:fishclick_time_record" json:"fishclick_time_record"`
	FishclickTimeDwell  int64   `gorm:"column:fishclick_time_dwell" json:"fishclick_time_dwell"`
	FishclickTimeClose  string  `gorm:"column:fishclick_time_close" json:"fishclick_time_close"`
}

func (FishClick) TableName() string { return "fishclick" }

// table fishmail
type FishMail struct {
	FishmailId                uint    `gorm:"column:fishmail_id" json:"fishmail_id"`
	FishmailUuid              string  `gorm:"column:fishmail_uuid" json:"fishmail_uuid"`
	FishmailWebEnable         string  `gorm:"column:fishmail_web_enable" json:"fishmail_web_enable"`
	FishmailWebUuid           string  `gorm:"column:fishmail_web_uuid" json:"fishmail_web_uuid"`
	FishmailState             string  `gorm:"column:fishmail_state" json:"fishmail_state"`
	FishmailName              string  `gorm:"column:fishmail_name" json:"fishmail_name"`
	FishmailMailTitle         string  `gorm:"column:fishmail_mail_title" json:"fishmail_mail_title"`
	FishmailMailText          string  `gorm:"column:fishmail_mail_text" json:"fishmail_mail_text"`
	FishmailFileEnable        string  `gorm:"column:fishmail_file_enable" json:"fishmail_file_enable"`
	FishmailFileType          string  `gorm:"column:fishmail_file_type" json:"fishmail_file_type"`
	FishmailFiletYpe          string  `gorm:"column:fishmail_filet_ype" json:"fishmail_filet_ype"`
	FishmailFileName          string  `gorm:"column:fishmail_file_name" json:"fishmail_file_name"`
	FishmailFilePath          string  `gorm:"column:fishmail_file_path" json:"fishmail_file_path"`
	FishmailFilePassword      string  `gorm:"column:fishmail_file_password" json:"fishmail_file_password"`
	FishmailHintContent       string  `gorm:"column:fishmail_hint_content" json:"fishmail_hint_content"`
	FishmailDemoType          string  `gorm:"column:fishmail_demo_type" json:"fishmail_demo_type"`
	FishmailDemoConfig        string  `gorm:"column:fishmail_demo_config" json:"fishmail_demo_config"`
	FishmailReceiptTrace      int64   `gorm:"column:fishmail_receipt_trace" json:"fishmail_receipt_trace"`
	FishmailTemplateid        int64   `gorm:"column:fishmail_templateid" json:"fishmail_templateid"`
	FishmailSmtpAddress       string  `gorm:"column:fishmail_smtp_address" json:"fishmail_smtp_address"`
	FishmailSmtpPort          int64   `gorm:"column:fishmail_smtp_port" json:"fishmail_smtp_port"`
	FishmailSmtpUsername      string  `gorm:"column:fishmail_smtp_username" json:"fishmail_smtp_username"`
	FishmailSmtpPassword      string  `gorm:"column:fishmail_smtp_password" json:"fishmail_smtp_password"`
	FishmailSmtpEncrypt       string  `gorm:"column:fishmail_smtp_encrypt" json:"fishmail_smtp_encrypt"`
	FishmailSendMail          string  `gorm:"column:fishmail_send_mail" json:"fishmail_send_mail"`
	FishmailSendName          string  `gorm:"column:fishmail_send_name" json:"fishmail_send_name"`
	FishmailSendSleep         int64   `gorm:"column:fishmail_send_sleep" json:"fishmail_send_sleep"`
	FishmailReturnAddress     string  `gorm:"column:fishmail_return_address" json:"fishmail_return_address"`
	FishmailProgressSendtrue  int64   `gorm:"column:fishmail_progress_sendtrue" json:"fishmail_progress_sendtrue"`
	FishmailProgressSendfalse int64   `gorm:"column:fishmail_progress_sendfalse" json:"fishmail_progress_sendfalse"`
	FishmailProgressSendall   int64   `gorm:"column:fishmail_progress_sendall" json:"fishmail_progress_sendall"`
	FishmailProgressOpen      int64   `gorm:"column:fishmail_progress_open" json:"fishmail_progress_open"`
	FishmailProgressDownload  int64   `gorm:"column:fishmail_progress_download" json:"fishmail_progress_download"`
	FishmailProgressSubmit    int64   `gorm:"column:fishmail_progress_submit" json:"fishmail_progress_submit"`
	FishmailTimeCreate        string  `gorm:"column:fishmail_time_create" json:"fishmail_time_create"`
	FishmailTimeUpdate        string  `gorm:"column:fishmail_time_update" json:"fishmail_time_update"`
}

func (FishMail) TableName() string { return "fishmail" }

// table fishtarget
type FishTarget struct {
	TargetId                     uint    `gorm:"column:target_id" json:"target_id"`
	TargetUuid                   string  `gorm:"column:target_uuid" json:"target_uuid"`
	TargetType                   string  `gorm:"column:target_type" json:"target_type"`
	TargetWebUuid                string  `gorm:"column:target_web_uuid" json:"target_web_uuid"`
	TargetMailUuid               string  `gorm:"column:target_mail_uuid" json:"target_mail_uuid"`
	TargetUsername               string  `gorm:"column:target_username" json:"target_username"`
	TargetMail                   string  `gorm:"column:target_mail" json:"target_mail"`
	TargetPhone                  string  `gorm:"column:target_phone" json:"target_phone"`
	TargetDepartment             string  `gorm:"column:target_department" json:"target_department"`
	TargetMailState              string  `gorm:"column:target_mail_state" json:"target_mail_state"`
	TargetMailRetry              int64   `gorm:"column:target_mail_retry" json:"target_mail_retry"`
	TargetMailLog                string  `gorm:"column:target_mail_log" json:"target_mail_log"`
	TargetTimeSend               string  `gorm:"column:target_time_send" json:"target_time_send"`
	TargetTimeSuccess            string  `gorm:"column:target_time_success" json:"target_time_success"`
	TargetTimeFail               string  `gorm:"column:target_time_fail" json:"target_time_fail"`
	TargetClickCountMailOpen     int64   `gorm:"column:target_click_count_mail_open" json:"target_click_count_mail_open"`
	TargetClickCountMailDownload int64   `gorm:"column:target_click_count_mail_download" json:"target_click_count_mail_download"`
	TargetClickCountMailRunning  int64   `gorm:"column:target_click_count_mail_running" json:"target_click_count_mail_running"`
	TargetClickCountWebOpen      int64   `gorm:"column:target_click_count_web_open" json:"target_click_count_web_open"`
	TargetClickCountWebSubmit    int64   `gorm:"column:target_click_count_web_submit" json:"target_click_count_web_submit"`
	TargetClickTimeMailOpen      string  `gorm:"column:target_click_time_mail_open" json:"target_click_time_mail_open"`
	TargetClickTimeMailDownload  string  `gorm:"column:target_click_time_mail_download" json:"target_click_time_mail_download"`
	TargetClickTimeMailRunning   string  `gorm:"column:target_click_time_mail_running" json:"target_click_time_mail_running"`
	TargetClickTimeWebOpen       string  `gorm:"column:target_click_time_web_open" json:"target_click_time_web_open"`
	TargetClickTimeWebSubmit     string  `gorm:"column:target_click_time_web_submit" json:"target_click_time_web_submit"`
}

func (FishTarget) TableName() string { return "fishtarget" }

// table fishweb
type FishWeb struct {
	FishwebId               uint    `gorm:"column:fishweb_id" json:"fishweb_id"`
	FishwebUuid             string  `gorm:"column:fishweb_uuid" json:"fishweb_uuid"`
	FishwebName             string  `gorm:"column:fishweb_name" json:"fishweb_name"`
	FishwebState            string  `gorm:"column:fishweb_state" json:"fishweb_state"`
	FishwebTemplateid       int64   `gorm:"column:fishweb_templateid" json:"fishweb_templateid"`
	FishwebListenIp         string  `gorm:"column:fishweb_listen_ip" json:"fishweb_listen_ip"`
	FishwebListenPort       int64   `gorm:"column:fishweb_listen_port" json:"fishweb_listen_port"`
	FishwebListenDomain     string  `gorm:"column:fishweb_listen_domain" json:"fishweb_listen_domain"`
	FishwebTlsKey           string  `gorm:"column:fishweb_tls_key" json:"fishweb_tls_key"`
	FishwebTlsCrt           string  `gorm:"column:fishweb_tls_crt" json:"fishweb_tls_crt"`
	FishwebDataStoreMode    string  `gorm:"column:fishweb_data_store_mode" json:"fishweb_data_store_mode"`
	FishwebDataMaskPosition string  `gorm:"column:fishweb_data_mask_position" json:"fishweb_data_mask_position"`
	FishwebDataMaskRatio    int64   `gorm:"column:fishweb_data_mask_ratio" json:"fishweb_data_mask_ratio"`
	FishwebDataMaskFields   string  `gorm:"column:fishweb_data_mask_fields" json:"fishweb_data_mask_fields"`
	FishwebProgressOpen     int64   `gorm:"column:fishweb_progress_open" json:"fishweb_progress_open"`
	FishwebProgressWrite    int64   `gorm:"column:fishweb_progress_write" json:"fishweb_progress_write"`
	FishwebTimeCreate       string  `gorm:"column:fishweb_time_create" json:"fishweb_time_create"`
	FishwebTimeUpdate       string  `gorm:"column:fishweb_time_update" json:"fishweb_time_update"`
}

func (FishWeb) TableName() string { return "fishweb" }

// table logintoken
type LoginToken struct {
	TokenHash string  `gorm:"column:token_hash" json:"token_hash"`
	Username  string  `gorm:"column:username" json:"username"`
	ExpiresAt int64   `gorm:"column:expires_at" json:"expires_at"`
	CreatedAt int64   `gorm:"column:created_at" json:"created_at"`
}

func (LoginToken) TableName() string { return "logintoken" }

// table mail_config
type MailConfig struct {
	MailConfigId     uint    `gorm:"column:mail_config_id" json:"mail_config_id"`
	MailSmtpAddress  string  `gorm:"column:mail_smtp_address" json:"mail_smtp_address"`
	MailSmtpPort     int64   `gorm:"column:mail_smtp_port" json:"mail_smtp_port"`
	MailSmtpUsername string  `gorm:"column:mail_smtp_username" json:"mail_smtp_username"`
	MailSmtpPassword string  `gorm:"column:mail_smtp_password" json:"mail_smtp_password"`
	MailSmtpEncrypt  string  `gorm:"column:mail_smtp_encrypt" json:"mail_smtp_encrypt"`
	MailSendMail     string  `gorm:"column:mail_send_mail" json:"mail_send_mail"`
	MailSendName     string  `gorm:"column:mail_send_name" json:"mail_send_name"`
}

func (MailConfig) TableName() string { return "mail_config" }

// table pushlog
type PushLog struct {
	PushlogId      uint    `gorm:"column:pushlog_id" json:"pushlog_id"`
	PushlogState   string  `gorm:"column:pushlog_state" json:"pushlog_state"`
	PushlogContent string  `gorm:"column:pushlog_content" json:"pushlog_content"`
	PushlogError   string  `gorm:"column:pushlog_error" json:"pushlog_error"`
}

func (PushLog) TableName() string { return "pushlog" }

// table report
type Report struct {
	ReportId        uint    `gorm:"column:report_id" json:"report_id"`
	ReportUuid      string  `gorm:"column:report_uuid" json:"report_uuid"`
	ReportWebUuid   string  `gorm:"column:report_web_uuid" json:"report_web_uuid"`
	ReportMailUuid  string  `gorm:"column:report_mail_uuid" json:"report_mail_uuid"`
	ReportName      string  `gorm:"column:report_name" json:"report_name"`
	ReportTimeStart string  `gorm:"column:report_time_start" json:"report_time_start"`
	ReportTimeEnd   string  `gorm:"column:report_time_end" json:"report_time_end"`
}

func (Report) TableName() string { return "report" }

// table study
type Study struct {
	StudyId         uint    `gorm:"column:study_id" json:"study_id"`
	StudyUuid       string  `gorm:"column:study_uuid" json:"study_uuid"`
	StudyTitle      string  `gorm:"column:study_title" json:"study_title"`
	StudyText       string  `gorm:"column:study_text" json:"study_text"`
	StudyTimeCreate string  `gorm:"column:study_time_create" json:"study_time_create"`
	StudyTimeUpdate string  `gorm:"column:study_time_update" json:"study_time_update"`
}

func (Study) TableName() string { return "study" }

// table system_config
type SystemConfig struct {
	SystemReproxyEnable  int     `gorm:"column:system_reproxy_enable" json:"system_reproxy_enable"`
	SystemReproxyAddress string  `gorm:"column:system_reproxy_address" json:"system_reproxy_address"`
	AiTimeout            int64   `gorm:"column:ai_timeout" json:"ai_timeout"`
	AiRetry              int64   `gorm:"column:ai_retry" json:"ai_retry"`
	AiDefaultVendor      string  `gorm:"column:ai_default_vendor" json:"ai_default_vendor"`
	AiDefaultModel       string  `gorm:"column:ai_default_model" json:"ai_default_model"`
	AiDeepseekEnable     int     `gorm:"column:ai_deepseek_enable" json:"ai_deepseek_enable"`
	AiDeepseekToken      string  `gorm:"column:ai_deepseek_token" json:"ai_deepseek_token"`
	AiDeepseekModel      string  `gorm:"column:ai_deepseek_model" json:"ai_deepseek_model"`
	AiAliyunEnable       int     `gorm:"column:ai_aliyun_enable" json:"ai_aliyun_enable"`
	AiAliyunToken        string  `gorm:"column:ai_aliyun_token" json:"ai_aliyun_token"`
	AiAliyunModel        string  `gorm:"column:ai_aliyun_model" json:"ai_aliyun_model"`
	AiNvidiaEnable       int     `gorm:"column:ai_nvidia_enable" json:"ai_nvidia_enable"`
	AiNvidiaToken        string  `gorm:"column:ai_nvidia_token" json:"ai_nvidia_token"`
	AiNvidiaModel        string  `gorm:"column:ai_nvidia_model" json:"ai_nvidia_model"`
	AiSiliconflowEnable  int     `gorm:"column:ai_siliconflow_enable" json:"ai_siliconflow_enable"`
	AiSiliconflowToken   string  `gorm:"column:ai_siliconflow_token" json:"ai_siliconflow_token"`
	AiSiliconflowModel   string  `gorm:"column:ai_siliconflow_model" json:"ai_siliconflow_model"`
	AiMinimaxEnable      int     `gorm:"column:ai_minimax_enable" json:"ai_minimax_enable"`
	AiMinimaxToken       string  `gorm:"column:ai_minimax_token" json:"ai_minimax_token"`
	AiMinimaxModel       string  `gorm:"column:ai_minimax_model" json:"ai_minimax_model"`
}

func (SystemConfig) TableName() string { return "system_config" }

// table templatemail
type TemplateMail struct {
	TemplatemailId         uint    `gorm:"column:templatemail_id" json:"templatemail_id"`
	TemplatemailUuid       string  `gorm:"column:templatemail_uuid" json:"templatemail_uuid"`
	TemplatemailType       string  `gorm:"column:templatemail_type" json:"templatemail_type"`
	TemplatemailName       string  `gorm:"column:templatemail_name" json:"templatemail_name"`
	TemplatemailInfo       string  `gorm:"column:templatemail_info" json:"templatemail_info"`
	TemplatemailTitle      string  `gorm:"column:templatemail_title" json:"templatemail_title"`
	TemplatemailText       string  `gorm:"column:templatemail_text" json:"templatemail_text"`
	TemplatemailFile       string  `gorm:"column:templatemail_file" json:"templatemail_file"`
	TemplatemailTimeCreate string  `gorm:"column:templatemail_time_create" json:"templatemail_time_create"`
	TemplatemailTimeUpdate string  `gorm:"column:templatemail_time_update" json:"templatemail_time_update"`
}

func (TemplateMail) TableName() string { return "templatemail" }

// table templateweb
type TemplateWeb struct {
	TemplatewebId            uint    `gorm:"column:templateweb_id" json:"templateweb_id"`
	TemplatewebUuid          string  `gorm:"column:templateweb_uuid" json:"templateweb_uuid"`
	TemplatewebType          string  `gorm:"column:templateweb_type" json:"templateweb_type"`
	TemplatewebName          string  `gorm:"column:templateweb_name" json:"templateweb_name"`
	TemplatewebInfo          string  `gorm:"column:templateweb_info" json:"templateweb_info"`
	TemplatewebText          string  `gorm:"column:templateweb_text" json:"templateweb_text"`
	TemplatewebSubmitType    string  `gorm:"column:templateweb_submit_type" json:"templateweb_submit_type"`
	TemplatewebSubmitText    string  `gorm:"column:templateweb_submit_text" json:"templateweb_submit_text"`
	TemplatewebCheckOnclick  int64   `gorm:"column:templateweb_check_onclick" json:"templateweb_check_onclick"`
	TemplatewebCheckOtherurl int64   `gorm:"column:templateweb_check_otherurl" json:"templateweb_check_otherurl"`
	TemplatewebTimeCreate    string  `gorm:"column:templateweb_time_create" json:"templateweb_time_create"`
	TemplatewebTimeUpdate    string  `gorm:"column:templateweb_time_update" json:"templateweb_time_update"`
}

func (TemplateWeb) TableName() string { return "templateweb" }
