package com.ruoyi.system.mapper;

import java.util.List;
import com.ruoyi.system.domain.AnaReport;

public interface AnaReportMapper 
{
    /**
     * 查询诊断报告，字段待定
     * 
     * @param id 诊断报告，字段待定主键
     * @return 诊断报告，字段待定
     */
    public AnaReport selectAnaReportById(Long id);

    /**
     * 查询诊断报告，字段待定列表
     * 
     * @param anaReport 诊断报告，字段待定
     * @return 诊断报告，字段待定集合
     */
    public List<AnaReport> selectAnaReportList(AnaReport anaReport);

    /**
     * 新增诊断报告，字段待定
     * 
     * @param anaReport 诊断报告，字段待定
     * @return 结果
     */
    public int insertAnaReport(AnaReport anaReport);

    /**
     * 修改诊断报告，字段待定
     * 
     * @param anaReport 诊断报告，字段待定
     * @return 结果
     */
    public int updateAnaReport(AnaReport anaReport);

    /**
     * 删除诊断报告，字段待定
     * 
     * @param id 诊断报告，字段待定主键
     * @return 结果
     */
    public int deleteAnaReportById(Long id);

    /**
     * 批量删除诊断报告，字段待定
     * 
     * @param ids 需要删除的数据主键集合
     * @return 结果
     */
    public int deleteAnaReportByIds(Long[] ids);
}
